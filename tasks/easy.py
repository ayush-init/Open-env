"""
Easy difficulty tasks for delivery environment.
"""
from typing import List
from models import DeliveryCase, DifficultyLevel
from env.delivery_env import DeliveryEnv


class EasyTasks:
    """
    Easy difficulty tasks with clear decision patterns.
    
    These cases have strong signals that make the correct decision obvious:
    - Complete delivery verification (OTP + photo + GPS)
    - High customer trust scores (>0.8)
    - Low refund counts (0-1)
    - Short complaint delays (0-3 days)
    - Clear evidence of delivery issues
    """
    
    def __init__(self, env: DeliveryEnv):
        """
        Initialize easy tasks.
        
        Args:
            env: Delivery environment instance
        """
        self.env = env
        self.cases = self._get_easy_cases()
    
    def _get_easy_cases(self) -> List[DeliveryCase]:
        """Get all easy difficulty cases."""
        return self.env.get_cases_by_difficulty("easy")
    
    def get_task_descriptions(self) -> List[str]:
        """Get descriptions of all easy tasks."""
        descriptions = []
        
        for i, case in enumerate(self.cases, 1):
            desc = f"Task {i}: {case.case_id}\n"
            desc += f"Order Value: ₹{case.order_value:.2f}\n"
            desc += f"Item Type: {case.item_type.value}\n"
            desc += f"Customer Trust: {case.trust_score:.2f}\n"
            desc += f"Complaint: {case.complaint_description}\n"
            desc += f"Delivery Proof: OTP={case.otp_verified}, Photo={case.delivery_photo}, GPS={case.gps_confirmed}\n"
            desc += "---"
            descriptions.append(desc)
        
        return descriptions
    
    def evaluate_baseline_performance(self) -> dict:
        """
        Evaluate baseline performance on easy tasks.
        
        Returns:
            Dictionary with baseline metrics
        """
        # Simple rule-based baseline for easy cases
        correct_decisions = 0
        total_cases = len(self.cases)
        
        for case in self.cases:
            predicted_action = self._baseline_decision_rule(case)
            if predicted_action == case.correct_action:
                correct_decisions += 1
        
        accuracy = correct_decisions / total_cases
        
        return {
            "total_cases": total_cases,
            "correct_decisions": correct_decisions,
            "accuracy": accuracy,
            "baseline_type": "rule_based_easy"
        }
    
    def _baseline_decision_rule(self, case: DeliveryCase) -> str:
        """
        Simple rule-based decision for easy cases.
        
        Args:
            case: Delivery case to evaluate
            
        Returns:
            Predicted action as string
        """
        # Easy cases have clear patterns
        
        # If delivery proof is complete and customer is trustworthy, issue is real
        if case.otp_verified and case.delivery_photo and case.gps_confirmed and case.trust_score > 0.8:
            
            # Perishable items with immediate complaint -> REPLACE
            if case.item_type.value == "perishable" and case.complaint_delay <= 1:
                return "REPLACE"
            
            # Damaged/wrong item complaints -> REFUND or REPLACE
            if any(keyword in case.complaint_description.lower() 
                   for keyword in ["damaged", "broken", "wrong", "missing", "empty"]):
                return "REFUND" if case.order_value < 500 else "REPLACE"
            
            # Delivery location issues -> REDELIVER
            if any(keyword in case.complaint_description.lower() 
                   for keyword in ["address", "location", "delivered to wrong", "never received"]):
                return "REDELIVER"
            
            # Default for legitimate issues with good customers
            return "REPLACE"
        
        # If no delivery proof but customer is excellent, still likely legitimate
        if case.trust_score > 0.9 and case.refund_count == 0:
            return "REPLACE"
        
        # Default fallback
        return "REPLACE"
    
    def get_case_by_index(self, index: int) -> DeliveryCase:
        """Get case by index (0-based)."""
        if 0 <= index < len(self.cases):
            return self.cases[index]
        raise IndexError(f"Index {index} out of range for {len(self.cases)} easy cases")
    
    def get_sample_cases(self, count: int = 3) -> List[DeliveryCase]:
        """Get sample easy cases for demonstration."""
        return self.cases[:count]
    
    def analyze_case_patterns(self) -> dict:
        """
        Analyze patterns in easy cases.
        
        Returns:
            Dictionary with pattern analysis
        """
        patterns = {
            "avg_order_value": sum(case.order_value for case in self.cases) / len(self.cases),
            "avg_trust_score": sum(case.trust_score for case in self.cases) / len(self.cases),
            "avg_complaint_delay": sum(case.complaint_delay for case in self.cases) / len(self.cases),
            "perishable_ratio": sum(1 for case in self.cases if case.item_type.value == "perishable") / len(self.cases),
            "complete_delivery_proof_ratio": sum(
                1 for case in self.cases 
                if case.otp_verified and case.delivery_photo and case.gps_confirmed
            ) / len(self.cases),
            "action_distribution": {}
        }
        
        # Action distribution
        for case in self.cases:
            action = case.correct_action.value
            patterns["action_distribution"][action] = patterns["action_distribution"].get(action, 0) + 1
        
        return patterns
    
    def run_single_task(self, case_id: str, agent_func) -> dict:
        """
        Run a single easy task with the provided agent.
        
        Args:
            case_id: ID of the case to run
            agent_func: Agent function that takes observation and returns Action
            
        Returns:
            Dictionary with task results
        """
        # Reset environment with specific case
        observation = self.env.reset(case_id=case_id)
        
        # Track episode
        steps = 0
        total_reward = 0.0
        action_taken = None
        
        while not observation.done and steps < 5:  # Easy cases shouldn't need many steps
            action = agent_func(observation)
            action_taken = action.action.value
            
            observation, reward, done, info = self.env.step(action)
            total_reward += reward
            steps += 1
            
            if done:
                break
        
        # Get the case for comparison
        case = self.env.get_case_by_id(case_id)
        
        return {
            "case_id": case_id,
            "difficulty": "easy",
            "action_taken": action_taken,
            "correct_action": case.correct_action.value,
            "action_correct": action_taken == case.correct_action.value,
            "total_reward": total_reward,
            "steps_taken": steps,
            "case_details": {
                "order_value": case.order_value,
                "item_type": case.item_type.value,
                "trust_score": case.trust_score,
                "complaint_delay": case.complaint_delay
            }
        }
