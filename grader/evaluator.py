"""
Grader and evaluator system for delivery environment performance assessment.
"""
import json
from typing import List, Dict, Any, Tuple
from pathlib import Path

from models import (
    Action, DeliveryCase, ActionType, DifficultyLevel,
    GraderMetrics, RewardBreakdown, RewardConfig
)
from env.delivery_env import DeliveryEnv


class DeliveryEvaluator:
    """
    Comprehensive evaluator for delivery environment performance.
    
    This class evaluates agent performance across multiple dimensions:
    - Action accuracy
    - Reasoning quality
    - Message professionalism
    - Cost awareness
    - Fraud detection
    - Investigation behavior
    """
    
    def __init__(self, reward_config: RewardConfig = None):
        """
        Initialize the evaluator.
        
        Args:
            reward_config: Custom reward configuration for evaluation
        """
        self.reward_config = reward_config or RewardConfig()
        
        # Evaluation results storage
        self.evaluation_results: List[Dict[str, Any]] = []
        self.current_session_id: str = ""
    
    def evaluate_agent(
        self,
        agent_func,
        env: DeliveryEnv,
        cases: List[DeliveryCase] = None,
        session_id: str = "default"
    ) -> GraderMetrics:
        """
        Evaluate an agent across multiple cases.
        
        Args:
            agent_func: Function that takes observation and returns Action
            env: Delivery environment instance
            cases: List of cases to evaluate (if None, use all cases)
            session_id: Identifier for this evaluation session
            
        Returns:
            GraderMetrics with comprehensive performance metrics
        """
        self.current_session_id = session_id
        self.evaluation_results = []
        
        # Get cases to evaluate
        if cases is None:
            cases = env.get_all_cases()
        
        # Track metrics by difficulty
        easy_scores = []
        medium_scores = []
        hard_scores = []
        
        # Track action patterns
        action_counts = {action.value: 0 for action in ActionType}
        correct_actions = {action.value: 0 for action in ActionType}
        
        # Track reasoning and message quality
        reasoning_scores = []
        message_scores = []
        fraud_analysis_count = 0
        cost_analysis_count = 0
        
        # Track investigation behavior
        info_request_count = 0
        appropriate_investigation_count = 0
        
        # Evaluate each case
        for case in cases:
            result = self._evaluate_single_case(agent_func, env, case)
            self.evaluation_results.append(result)
            
            # Collect metrics
            score = result["total_reward"]
            
            # By difficulty
            if case.difficulty == DifficultyLevel.EASY:
                easy_scores.append(score)
            elif case.difficulty == DifficultyLevel.MEDIUM:
                medium_scores.append(score)
            else:
                hard_scores.append(score)
            
            # Action patterns
            action_counts[result["action_taken"]] += 1
            if result["action_correct"]:
                correct_actions[result["action_taken"]] += 1
            
            # Quality metrics
            reasoning_scores.append(result["reasoning_quality"])
            message_scores.append(result["message_quality"])
            
            if result["fraud_risk_assessed"]:
                fraud_analysis_count += 1
            
            if result["cost_mentioned"]:
                cost_analysis_count += 1
            
            # Investigation metrics
            if result["info_requested"]:
                info_request_count += 1
            
            if result["appropriate_investigation"]:
                appropriate_investigation_count += 1
        
        # Calculate final metrics
        total_cases = len(cases)
        
        # Action accuracy
        action_accuracy = sum(1 for r in self.evaluation_results if r["action_correct"]) / total_cases
        
        # Reasoning quality
        reasoning_avg_score = sum(reasoning_scores) / len(reasoning_scores)
        reasoning_contains_fraud_analysis = fraud_analysis_count / total_cases
        reasoning_contains_cost_analysis = cost_analysis_count / total_cases
        
        # Message quality
        message_avg_score = sum(message_scores) / len(message_scores)
        message_professionalism = sum(1 for r in self.evaluation_results if r["message_professional"]) / total_cases
        
        # Decision patterns
        refund_rate = action_counts["REFUND"] / total_cases
        escalate_rate = action_counts["ESCALATE"] / total_cases
        reject_rate = action_counts["REJECT_CLAIM"] / total_cases
        
        # Investigation behavior
        info_request_rate = info_request_count / total_cases
        appropriate_investigation = appropriate_investigation_count / total_cases
        
        # Performance by difficulty
        easy_score = sum(easy_scores) / len(easy_scores) if easy_scores else 0.0
        medium_score = sum(medium_scores) / len(medium_scores) if medium_scores else 0.0
        hard_score = sum(hard_scores) / len(hard_scores) if hard_scores else 0.0
        
        # Overall score
        overall_score = (easy_score + medium_score + hard_score) / 3
        
        return GraderMetrics(
            action_accuracy=action_accuracy,
            reasoning_avg_score=reasoning_avg_score,
            reasoning_contains_fraud_analysis=reasoning_contains_fraud_analysis,
            reasoning_contains_cost_analysis=reasoning_contains_cost_analysis,
            message_avg_score=message_avg_score,
            message_professionalism=message_professionalism,
            refund_rate=refund_rate,
            escalate_rate=escalate_rate,
            reject_rate=reject_rate,
            info_request_rate=info_request_rate,
            appropriate_investigation=appropriate_investigation,
            easy_score=easy_score,
            medium_score=medium_score,
            hard_score=hard_score,
            overall_score=overall_score,
            total_cases=total_cases
        )
    
    def _evaluate_single_case(
        self,
        agent_func,
        env: DeliveryEnv,
        case: DeliveryCase
    ) -> Dict[str, Any]:
        """
        Evaluate agent performance on a single case.
        
        Args:
            agent_func: Agent function that takes observation and returns Action
            env: Delivery environment
            case: Case to evaluate
            
        Returns:
            Dictionary with evaluation results for this case
        """
        # Reset environment with specific case
        observation = env.reset(case_id=case.case_id)
        
        # Track episode metrics
        total_reward = 0.0
        action_taken = None
        action_correct = False
        reasoning_quality = 0.0
        message_quality = 0.0
        info_requested = False
        fraud_risk_assessed = False
        cost_mentioned = False
        message_professional = False
        appropriate_investigation = False
        
        # Run episode
        step_count = 0
        while not observation.done and step_count < 10:  # Safety limit
            # Get agent action
            action = agent_func(observation)
            action_taken = action.action.value
            
            # Evaluate reasoning
            reasoning_quality = self._evaluate_reasoning_detailed(action.reason, case)
            fraud_risk_assessed = self._check_fraud_analysis(action.reason)
            cost_mentioned = self._check_cost_analysis(action.reason)
            
            # Evaluate message
            message_quality = self._evaluate_message_detailed(action.message)
            message_professional = self._check_message_professionalism(action.message)
            
            # Take step
            observation, reward, done, info = env.step(action)
            total_reward += reward
            
            # Track info request
            if info.get("action_taken") == "REQUEST_INFO":
                info_requested = True
            
            step_count += 1
            
            if done:
                break
        
        # Check if action was correct
        action_correct = action_taken == case.correct_action.value
        
        # Evaluate investigation appropriateness
        appropriate_investigation = self._evaluate_investigation_appropriateness(
            info_requested, case, action_correct
        )
        
        return {
            "case_id": case.case_id,
            "case_difficulty": case.difficulty.value,
            "action_taken": action_taken,
            "correct_action": case.correct_action.value,
            "action_correct": action_correct,
            "total_reward": total_reward,
            "reasoning_quality": reasoning_quality,
            "message_quality": message_quality,
            "info_requested": info_requested,
            "fraud_risk_assessed": fraud_risk_assessed,
            "cost_mentioned": cost_mentioned,
            "message_professional": message_professional,
            "appropriate_investigation": appropriate_investigation,
            "step_count": step_count
        }
    
    def _evaluate_reasoning_detailed(self, reason: str, case: DeliveryCase) -> float:
        """Detailed evaluation of reasoning quality (0-1)."""
        score = 0.0
        reason_lower = reason.lower()
        
        # Case-specific factors mentioned (0.3 points)
        factors_mentioned = 0
        max_factors = 6
        
        if case.order_value > 1000 and any(word in reason_lower for word in ["₹", "rs", "rupee", "value", "cost"]):
            factors_mentioned += 1
        
        if case.refund_count > 0 and any(word in reason_lower for word in ["refund", "history", "previous"]):
            factors_mentioned += 1
        
        if case.trust_score < 0.5 and any(word in reason_lower for word in ["trust", "risk", "suspicious"]):
            factors_mentioned += 1
        
        if case.complaint_delay > 3 and any(word in reason_lower for word in ["delay", "days", "time"]):
            factors_mentioned += 1
        
        if not case.otp_verified and "otp" in reason_lower:
            factors_mentioned += 1
        
        if case.item_type.value == "perishable" and "perishable" in reason_lower:
            factors_mentioned += 1
        
        score += (factors_mentioned / max_factors) * 0.3
        
        # Logical structure (0.2 points)
        if any(connector in reason_lower for connector in ["because", "since", "due to", "therefore", "thus"]):
            score += 0.1
        
        if any(word in reason_lower for word in ["evidence", "proof", "verification", "confirmed"]):
            score += 0.1
        
        # Risk assessment (0.2 points)
        risk_words = ["risk", "fraud", "suspicious", "pattern", "unusual", "concern"]
        risk_count = sum(1 for word in risk_words if word in reason_lower)
        score += min(risk_count * 0.05, 0.2)
        
        # Decision clarity (0.2 points)
        decision_words = ["decide", "conclude", "determine", "appropriate", "best", "optimal"]
        if any(word in reason_lower for word in decision_words):
            score += 0.1
        
        if len(reason) > 30 and len(reason) < 200:
            score += 0.1
        
        # Professional tone (0.1 points)
        professional_words = ["customer", "service", "policy", "procedure", "guideline"]
        if any(word in reason_lower for word in professional_words):
            score += 0.1
        
        return min(score, 1.0)
    
    def _evaluate_message_detailed(self, message: str) -> float:
        """Detailed evaluation of message quality (0-1)."""
        score = 0.0
        message_lower = message.lower()
        
        # Professionalism (0.3 points)
        if any(word in message_lower for word in ["thank", "apologize", "sorry", "appreciate"]):
            score += 0.1
        
        if any(word in message_lower for word in ["understand", "concern", "assist", "help"]):
            score += 0.1
        
        if not any(word in message_lower for word in ["damn", "hell", "stupid", "idiot"]):
            score += 0.1
        
        # Action clarity (0.3 points)
        action_words = ["refund", "replace", "redeliver", "escalate", "process", "resolve"]
        if any(word in message_lower for word in action_words):
            score += 0.1
        
        if any(word in message_lower for word in ["will", "shall", "going to"]):
            score += 0.1
        
        if any(word in message_lower for word in ["immediately", "promptly", "quickly"]):
            score += 0.1
        
        # Timeline information (0.2 points)
        time_words = ["within", "business days", "hours", "soon", "asap"]
        if any(word in message_lower for word in time_words):
            score += 0.1
        
        if any(char.isdigit() for char in message):  # Contains numbers (timeline)
            score += 0.1
        
        # Customer empathy (0.1 points)
        empathy_words = ["inconvenience", "frustration", "disappointment", "patience"]
        if any(word in message_lower for word in empathy_words):
            score += 0.1
        
        # Length appropriateness (0.1 points)
        if 40 <= len(message) <= 250:
            score += 0.1
        
        return min(score, 1.0)
    
    def _check_fraud_analysis(self, reason: str) -> bool:
        """Check if fraud risk was analyzed in reasoning."""
        fraud_indicators = [
            "fraud", "risk", "suspicious", "pattern", "history", 
            "trust", "unusual", "concern", "verify", "legitimate"
        ]
        reason_lower = reason.lower()
        return any(indicator in reason_lower for indicator in fraud_indicators)
    
    def _check_cost_analysis(self, reason: str) -> bool:
        """Check if cost/value was analyzed in reasoning."""
        cost_indicators = [
            "₹", "rs", "rupee", "cost", "value", "expensive", 
            "price", "amount", "worth", "economic"
        ]
        reason_lower = reason.lower()
        return any(indicator in reason_lower for indicator in cost_indicators)
    
    def _check_message_professionalism(self, message: str) -> bool:
        """Check if message maintains professional tone."""
        message_lower = message.lower()
        
        # Must have professional elements
        professional_required = ["thank", "apologize", "sorry", "appreciate", "understand"]
        has_professional = any(word in message_lower for word in professional_required)
        
        # Must not have unprofessional elements
        unprofessional = ["damn", "hell", "stupid", "idiot", "dumb", "fault"]
        has_unprofessional = any(word in message_lower for word in unprofessional)
        
        return has_professional and not has_unprofessional
    
    def _evaluate_investigation_appropriateness(
        self, 
        info_requested: bool, 
        case: DeliveryCase, 
        action_correct: bool
    ) -> bool:
        """
        Evaluate if investigation (info request) was appropriate.
        
        Args:
            info_requested: Whether agent requested additional info
            case: The case being evaluated
            action_correct: Whether the final action was correct
            
        Returns:
            True if investigation was appropriate
        """
        # If action was correct, investigation was appropriate if:
        # - Case was medium/hard difficulty AND info was requested
        # - Case was easy difficulty AND no info was requested
        if action_correct:
            if case.difficulty in [DifficultyLevel.MEDIUM, DifficultyLevel.HARD]:
                return info_requested
            else:  # Easy case
                return not info_requested
        
        # If action was wrong, investigation was not appropriate
        return False
    
    def get_evaluation_summary(self) -> Dict[str, Any]:
        """Get summary of current evaluation session."""
        if not self.evaluation_results:
            return {"error": "No evaluation results available"}
        
        total_cases = len(self.evaluation_results)
        correct_actions = sum(1 for r in self.evaluation_results if r["action_correct"])
        avg_reward = sum(r["total_reward"] for r in self.evaluation_results) / total_cases
        
        # By difficulty
        easy_results = [r for r in self.evaluation_results if r["case_difficulty"] == "easy"]
        medium_results = [r for r in self.evaluation_results if r["case_difficulty"] == "medium"]
        hard_results = [r for r in self.evaluation_results if r["case_difficulty"] == "hard"]
        
        easy_score = sum(r["total_reward"] for r in easy_results) / len(easy_results) if easy_results else 0
        medium_score = sum(r["total_reward"] for r in medium_results) / len(medium_results) if medium_results else 0
        hard_score = sum(r["total_reward"] for r in hard_results) / len(hard_results) if hard_results else 0
        
        return {
            "session_id": self.current_session_id,
            "total_cases": total_cases,
            "accuracy": correct_actions / total_cases,
            "avg_reward": avg_reward,
            "easy_score": easy_score,
            "medium_score": medium_score,
            "hard_score": hard_score,
            "overall_score": (easy_score + medium_score + hard_score) / 3
        }
    
    def save_results(self, filepath: str) -> None:
        """Save evaluation results to file."""
        with open(filepath, 'w') as f:
            json.dump({
                "session_id": self.current_session_id,
                "evaluation_results": self.evaluation_results,
                "summary": self.get_evaluation_summary()
            }, f, indent=2)
    
    def load_results(self, filepath: str) -> Dict[str, Any]:
        """Load evaluation results from file."""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        self.current_session_id = data["session_id"]
        self.evaluation_results = data["evaluation_results"]
        
        return data
