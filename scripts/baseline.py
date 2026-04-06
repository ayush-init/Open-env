#!/usr/bin/env python3
"""
Baseline agent implementation using OpenAI API for delivery environment evaluation.
"""
import os
import json
import time
from typing import Dict, Any, Optional
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent))

from models import Observation, Action, ActionType
from env.delivery_env import DeliveryEnv
from grader.evaluator import DeliveryEvaluator
from tasks import EasyTasks, MediumTasks, HardTasks


class OpenAIBaselineAgent:
    """
    Baseline agent using OpenAI API for delivery decision making.
    
    This agent uses GPT models to analyze delivery cases and make decisions
    about refunds, replacements, redelivery, escalations, or claim rejections.
    """
    
    def __init__(
        self,
        model_name: str = "gpt-3.5-turbo",
        temperature: float = 0.0,
        max_tokens: int = 500,
        api_key: Optional[str] = None
    ):
        """
        Initialize the OpenAI baseline agent.
        
        Args:
            model_name: OpenAI model to use
            temperature: Sampling temperature (0 for deterministic)
            max_tokens: Maximum tokens in response
            api_key: OpenAI API key (if None, reads from environment)
        """
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Set up OpenAI client
        try:
            import openai
            self.client = openai.OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
            self.openai_available = True
        except ImportError:
            print("Warning: OpenAI package not installed. Using mock agent.")
            self.openai_available = False
            self.client = None
        
        # Statistics
        self.total_requests = 0
        self.total_tokens_used = 0
        self.total_response_time = 0.0
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are an expert customer service agent for an e-commerce delivery platform. Your task is to analyze delivery complaint cases and make intelligent decisions.

You must respond with a JSON object containing:
{
  "action": "REFUND" | "REPLACE" | "REDELIVER" | "ESCALATE" | "REJECT_CLAIM" | "REQUEST_INFO",
  "reason": "Detailed reasoning for your decision (50-200 words)",
  "message": "Professional customer-facing message (50-150 words)"
}

DECISION GUIDELINES:

1. REFUND: Use for damaged items, low-value issues, or when replacement isn't feasible
2. REPLACE: Use for wrong items, defective products, or perishable items that spoiled
3. REDELIVER: Use when package wasn't delivered to correct address or location issues
4. ESCALATE: Use for high-value items (>₹1500), complex cases, or when unsure
5. REJECT_CLAIM: Use when fraud risk is high (low trust score, multiple refunds, no proof)
6. REQUEST_INFO: Use when you need more information to make a proper decision

ANALYSIS FACTORS:
- Order value (cost sensitivity)
- Delivery proof (OTP, photo, GPS verification)
- Customer trust score and refund history
- Complaint delay (immediate vs delayed complaints)
- Item type (perishable items need faster resolution)
- Location type (urban vs rural delivery challenges)

Always consider fraud detection, cost impact, and customer satisfaction. Be professional and empathetic in your messages."""
    
    def format_observation_for_prompt(self, observation: Observation) -> str:
        """Format observation for the AI prompt."""
        case = observation.case
        
        # Build case description
        case_info = f"""CASE DETAILS:
Case ID: {case.case_id}
Order Value: ₹{case.order_value:.2f}
Item Type: {case.item_type.value}
Location Type: {case.location_type.value}

DELIVERY VERIFICATION:
OTP Verified: {case.otp_verified}
Delivery Photo: {case.delivery_photo}
GPS Confirmed: {case.gps_confirmed}

CUSTOMER INFORMATION:
Trust Score: {case.trust_score:.2f} (0-1 scale)
Previous Refunds: {case.refund_count}
Complaint Delay: {case.complaint_delay} days

COMPLAINT:
"{case.complaint_description}"

"""
        
        # Add hidden fields if revealed
        if observation.hidden_fields_revealed:
            case_info += f"""
ADDITIONAL INFORMATION (Revealed):
Customer Age: {case.customer_age_months} months
Previous Complaints: {case.previous_complaints}
Delivery Partner Rating: {case.delivery_partner_rating}/5.0

"""
        
        # Add context
        case_info += f"""CONTEXT:
Current Step: {observation.step_count}/{observation.max_steps}
Info Already Requested: {observation.info_requested}

Please analyze this case and provide your decision."""
        
        return case_info
    
    def parse_ai_response(self, response_text: str) -> Dict[str, str]:
        """Parse AI response to extract action, reason, and message."""
        try:
            # Try to parse as JSON
            response_dict = json.loads(response_text)
            
            # Validate required fields
            if not all(key in response_dict for key in ["action", "reason", "message"]):
                raise ValueError("Missing required fields in response")
            
            # Validate action
            valid_actions = [action.value for action in ActionType]
            if response_dict["action"] not in valid_actions:
                raise ValueError(f"Invalid action: {response_dict['action']}")
            
            return response_dict
            
        except json.JSONDecodeError:
            # Try to extract information from non-JSON response
            lines = response_text.strip().split('\n')
            result = {"action": "ESCALATE", "reason": "", "message": ""}
            
            for line in lines:
                line_lower = line.lower()
                if "action:" in line_lower:
                    for action in valid_actions:
                        if action.lower() in line_lower:
                            result["action"] = action
                            break
                elif "reason:" in line_lower:
                    result["reason"] = line.split(":", 1)[1].strip()
                elif "message:" in line_lower:
                    result["message"] = line.split(":", 1)[1].strip()
            
            # Fallback if parsing failed
            if not result["reason"] or not result["message"]:
                result["reason"] = "Unable to parse AI response properly. Escalating for human review."
                result["message"] = "We need additional time to review your case. A specialist will contact you shortly."
            
            return result
    
    def get_action(self, observation: Observation) -> Action:
        """
        Get action from the AI agent.
        
        Args:
            observation: Current environment observation
            
        Returns:
            Action object with decision
        """
        if not self.openai_available:
            # Mock response for testing without OpenAI
            return self._get_mock_action(observation)
        
        # Format prompt
        user_prompt = self.format_observation_for_prompt(observation)
        
        # Make API request
        start_time = time.time()
        
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response_time = time.time() - start_time
            response_text = response.choices[0].message.content
            
            # Update statistics
            self.total_requests += 1
            self.total_response_time += response_time
            if hasattr(response, 'usage'):
                self.total_tokens_used += response.usage.total_tokens
            
            # Parse response
            parsed_response = self.parse_ai_response(response_text)
            
            # Create and return Action
            return Action(
                action=ActionType(parsed_response["action"]),
                reason=parsed_response["reason"],
                message=parsed_response["message"]
            )
            
        except Exception as e:
            print(f"Error in OpenAI API call: {e}")
            # Fallback to mock action
            return self._get_mock_action(observation)
    
    def _get_mock_action(self, observation: Observation) -> Action:
        """Get mock action when OpenAI is not available."""
        case = observation.case
        
        # Simple rule-based mock
        if case.trust_score > 0.8 and case.refund_count == 0:
            action = "REPLACE"
            reason = "Customer has excellent trust score with no refund history. Issue appears legitimate based on delivery verification."
            message = "Thank you for your patience. We're sending you a replacement right away and apologize for the inconvenience."
        elif case.trust_score < 0.4 or case.refund_count > 2:
            action = "REJECT_CLAIM"
            reason = "Customer has low trust score with multiple refund history and insufficient delivery proof. Fraud risk assessment indicates claim should be rejected."
            message = "After careful review of your case, we're unable to approve this claim. If you believe this is an error, please contact our customer support team."
        elif case.order_value > 1500:
            action = "ESCALATE"
            reason = "High-value order requires additional review by senior team due to risk assessment and policy requirements."
            message = "Your case requires special attention from our senior team. They will review your case and contact you within 24 hours."
        else:
            action = "REQUEST_INFO"
            reason = "Need additional information to make proper decision given mixed signals in delivery verification and customer history."
            message = "We're reviewing your case and need a bit more information. Our team will contact you shortly to help resolve this matter."
        
        return Action(
            action=ActionType(action),
            reason=reason,
            message=message
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get agent usage statistics."""
        avg_response_time = self.total_response_time / self.total_requests if self.total_requests > 0 else 0
        
        return {
            "total_requests": self.total_requests,
            "total_tokens_used": self.total_tokens_used,
            "average_response_time": avg_response_time,
            "model_name": self.model_name,
            "openai_available": self.openai_available
        }


def run_baseline_evaluation(
    model_name: str = "gpt-3.5-turbo",
    sample_size: Optional[int] = None,
    save_results: bool = True
) -> Dict[str, Any]:
    """
    Run complete baseline evaluation across all difficulty levels.
    
    Args:
        model_name: OpenAI model to use
        sample_size: Number of cases to evaluate per difficulty (None for all)
        save_results: Whether to save results to file
        
    Returns:
        Dictionary with evaluation results
    """
    print("Starting baseline evaluation...")
    
    # Initialize components
    env = DeliveryEnv()
    agent = OpenAIBaselineAgent(model_name=model_name)
    evaluator = DeliveryEvaluator()
    
    # Get task sets
    easy_tasks = EasyTasks(env)
    medium_tasks = MediumTasks(env)
    hard_tasks = HardTasks(env)
    
    # Sample cases if specified
    easy_cases = easy_tasks.get_sample_cases(sample_size) if sample_size else easy_tasks.cases
    medium_cases = medium_tasks.get_sample_cases(sample_size) if sample_size else medium_tasks.cases
    hard_cases = hard_tasks.get_sample_cases(sample_size) if sample_size else hard_tasks.cases
    
    print(f"Evaluating {len(easy_cases)} easy cases...")
    easy_metrics = evaluator.evaluate_agent(agent.get_action, env, easy_cases, "easy_baseline")
    
    print(f"Evaluating {len(medium_cases)} medium cases...")
    medium_metrics = evaluator.evaluate_agent(agent.get_action, env, medium_cases, "medium_baseline")
    
    print(f"Evaluating {len(hard_cases)} hard cases...")
    hard_metrics = evaluator.evaluate_agent(agent.get_action, env, hard_cases, "hard_baseline")
    
    # Compile results
    results = {
        "model_name": model_name,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sample_size": sample_size,
        "agent_stats": agent.get_statistics(),
        "easy_metrics": easy_metrics.dict(),
        "medium_metrics": medium_metrics.dict(),
        "hard_metrics": hard_metrics.dict(),
        "overall_metrics": {
            "total_cases": easy_metrics.total_cases + medium_metrics.total_cases + hard_metrics.total_cases,
            "overall_score": (easy_metrics.overall_score + medium_metrics.overall_score + hard_metrics.overall_score) / 3,
            "easy_score": easy_metrics.overall_score,
            "medium_score": medium_metrics.overall_score,
            "hard_score": hard_metrics.overall_score
        }
    }
    
    # Save results if requested
    if save_results:
        results_dir = Path(__file__).parent / "results"
        results_dir.mkdir(exist_ok=True)
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = results_dir / f"baseline_results_{model_name}_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"Results saved to: {results_file}")
    
    # Print summary
    print("\n" + "="*50)
    print("BASELINE EVALUATION SUMMARY")
    print("="*50)
    print(f"Model: {model_name}")
    print(f"Total Cases: {results['overall_metrics']['total_cases']}")
    print(f"Easy Score: {results['overall_metrics']['easy_score']:.3f}")
    print(f"Medium Score: {results['overall_metrics']['medium_score']:.3f}")
    print(f"Hard Score: {results['overall_metrics']['hard_score']:.3f}")
    print(f"Overall Score: {results['overall_metrics']['overall_score']:.3f}")
    print(f"Agent Requests: {results['agent_stats']['total_requests']}")
    print(f"Tokens Used: {results['agent_stats']['total_tokens_used']}")
    print("="*50)
    
    return results


def run_single_case_demo(case_id: str, model_name: str = "gpt-3.5-turbo") -> Dict[str, Any]:
    """
    Run a single case demonstration.
    
    Args:
        case_id: ID of the case to run
        model_name: OpenAI model to use
        
    Returns:
        Dictionary with case results
    """
    print(f"Running demo for case: {case_id}")
    
    # Initialize components
    env = DeliveryEnv()
    agent = OpenAIBaselineAgent(model_name=model_name)
    
    # Run the case
    observation = env.reset(case_id=case_id)
    
    print(f"Case Details:")
    print(f"  Order Value: ₹{observation.case.order_value:.2f}")
    print(f"  Item Type: {observation.case.item_type.value}")
    print(f"  Trust Score: {observation.case.trust_score:.2f}")
    print(f"  Complaint: {observation.case.complaint_description}")
    print(f"  Delivery Proof: OTP={observation.case.otp_verified}, Photo={observation.case.delivery_photo}, GPS={observation.case.gps_confirmed}")
    
    step = 0
    total_reward = 0.0
    
    while not observation.done and step < 5:
        print(f"\n--- Step {step + 1} ---")
        
        action = agent.get_action(observation)
        print(f"Agent Action: {action.action.value}")
        print(f"Reason: {action.reason}")
        print(f"Message: {action.message}")
        
        observation, reward, done, info = env.step(action)
        total_reward += reward
        step += 1
        
        print(f"Reward: {reward:.3f}")
        print(f"Done: {done}")
        
        if done:
            break
    
    # Get final results
    case = env.get_case_by_id(case_id)
    
    results = {
        "case_id": case_id,
        "correct_action": case.correct_action.value,
        "action_taken": action.action.value,
        "action_correct": action.action.value == case.correct_action.value,
        "total_reward": total_reward,
        "steps_taken": step,
        "agent_stats": agent.get_statistics()
    }
    
    print(f"\n--- Results ---")
    print(f"Correct Action: {results['correct_action']}")
    print(f"Action Taken: {results['action_taken']}")
    print(f"Correct: {results['action_correct']}")
    print(f"Total Reward: {results['total_reward']:.3f}")
    print(f"Steps Taken: {results['steps_taken']}")
    
    return results


if __name__ == "__main__":
    # Check if OpenAI API key is available
    if not os.getenv("OPENAI_API_KEY"):
        print("Warning: OPENAI_API_KEY environment variable not set.")
        print("The agent will run in mock mode without OpenAI API calls.")
        print("Set the environment variable to use real OpenAI API.")
        print()
    
    # Run baseline evaluation
    results = run_baseline_evaluation(sample_size=3)  # Small sample for demo
    
    # Optional: Run single case demo
    # demo_results = run_single_case_demo("EASY_001")
