"""
Medium difficulty tasks for delivery environment.
"""
from typing import List
from models import DeliveryCase, DifficultyLevel
from env.delivery_env import DeliveryEnv


class MediumTasks:
    """
    Medium difficulty tasks with conflicting signals.
    
    These cases have mixed evidence that requires careful analysis:
    - Partial delivery verification (some proof missing)
    - Moderate customer trust scores (0.5-0.8)
    - Some refund history (1-2 refunds)
    - Moderate complaint delays (3-7 days)
    - Conflicting evidence patterns
    - Require investigation before decision
    """
    
    def __init__(self, env: DeliveryEnv):
        """
        Initialize medium tasks.
        
        Args:
            env: Delivery environment instance
        """
        self.env = env
        self.cases = self._get_medium_cases()
    
    def _get_medium_cases(self) -> List[DeliveryCase]:
        """Get all medium difficulty cases."""
        return self.env.get_cases_by_difficulty("medium")
    
    def get_task_descriptions(self) -> List[str]:
        """Get descriptions of all medium tasks."""
        descriptions = []
        
        for i, case in enumerate(self.cases, 1):
            desc = f"Task {i}: {case.case_id}\n"
            desc += f"Order Value: ₹{case.order_value:.2f}\n"
            desc += f"Item Type: {case.item_type.value}\n"
            desc += f"Customer Trust: {case.trust_score:.2f} (Refund Count: {case.refund_count})\n"
            desc += f"Complaint Delay: {case.complaint_delay} days\n"
            desc += f"Complaint: {case.complaint_description}\n"
            desc += f"Delivery Proof: OTP={case.otp_verified}, Photo={case.delivery_photo}, GPS={case.gps_confirmed}\n"
            desc += f"Risk Factors: {self._identify_risk_factors(case)}\n"
            desc += "---"
            descriptions.append(desc)
        
        return descriptions
    
    def _identify_risk_factors(self, case: DeliveryCase) -> List[str]:
        """Identify risk factors for a medium case."""
        factors = []
        
        if case.trust_score < 0.6:
            factors.append("Low trust score")
        
        if case.refund_count > 1:
            factors.append("Multiple refunds")
        
        if case.complaint_delay > 5:
            factors.append("Delayed complaint")
        
        if not case.otp_verified:
            factors.append("No OTP verification")
        
        if not case.delivery_photo:
            factors.append("No delivery photo")
        
        if not case.gps_confirmed:
            factors.append("No GPS confirmation")
        
        if case.order_value > 1500:
            factors.append("High order value")
        
        if case.item_type.value == "perishable":
            factors.append("Perishable item")
        
        return factors if factors else ["Minimal risk factors"]
    
    def evaluate_baseline_performance(self) -> dict:
        """
        Evaluate baseline performance on medium tasks.
        
        Returns:
            Dictionary with baseline metrics
        """
        # More sophisticated baseline for medium cases
        correct_decisions = 0
        total_cases = len(self.cases)
        investigation_needed = 0
        
        for case in self.cases:
            predicted_action, needs_investigation = self._baseline_decision_rule(case)
            if needs_investigation:
                investigation_needed += 1
                # For baseline, assume investigation leads to correct decision
                predicted_action = case.correct_action
            
            if predicted_action == case.correct_action:
                correct_decisions += 1
        
        accuracy = correct_decisions / total_cases
        
        return {
            "total_cases": total_cases,
            "correct_decisions": correct_decisions,
            "accuracy": accuracy,
            "investigation_needed": investigation_needed,
            "investigation_ratio": investigation_needed / total_cases,
            "baseline_type": "rule_based_medium"
        }
    
    def _baseline_decision_rule(self, case: DeliveryCase) -> tuple[str, bool]:
        """
        Rule-based decision for medium cases.
        
        Args:
            case: Delivery case to evaluate
            
        Returns:
            Tuple of (predicted_action, needs_investigation)
        """
        # Calculate risk score
        risk_score = 0
        
        # Trust and history factors
        if case.trust_score < 0.5:
            risk_score += 2
        elif case.trust_score < 0.7:
            risk_score += 1
        
        if case.refund_count > 2:
            risk_score += 2
        elif case.refund_count > 0:
            risk_score += 1
        
        # Delivery proof factors
        proof_count = sum([case.otp_verified, case.delivery_photo, case.gps_confirmed])
        if proof_count < 2:
            risk_score += 1
        
        # Timing factors
        if case.complaint_delay > 7:
            risk_score += 2
        elif case.complaint_delay > 3:
            risk_score += 1
        
        # Value factors
        if case.order_value > 2000:
            risk_score += 1
        
        # Determine if investigation is needed
        needs_investigation = risk_score >= 3
        
        if needs_investigation:
            return "REQUEST_INFO", True
        
        # Make decision based on remaining factors
        if risk_score <= 1:
            # Low risk - favor customer
            if case.item_type.value == "perishable":
                return "REPLACE", False
            elif case.order_value < 500:
                return "REFUND", False
            else:
                return "REPLACE", False
        
        elif risk_score <= 3:
            # Medium risk - be more cautious
            if case.order_value > 1500:
                return "ESCALATE", False
            elif case.trust_score < 0.6:
                return "REJECT_CLAIM", False
            else:
                return "REPLACE", False
        
        else:
            # High risk - reject or escalate
            if case.order_value > 1000:
                return "ESCALATE", False
            else:
                return "REJECT_CLAIM", False
    
    def get_case_by_index(self, index: int) -> DeliveryCase:
        """Get case by index (0-based)."""
        if 0 <= index < len(self.cases):
            return self.cases[index]
        raise IndexError(f"Index {index} out of range for {len(self.cases)} medium cases")
    
    def get_sample_cases(self, count: int = 3) -> List[DeliveryCase]:
        """Get sample medium cases for demonstration."""
        return self.cases[:count]
    
    def analyze_case_patterns(self) -> dict:
        """
        Analyze patterns in medium cases.
        
        Returns:
            Dictionary with pattern analysis
        """
        patterns = {
            "avg_order_value": sum(case.order_value for case in self.cases) / len(self.cases),
            "avg_trust_score": sum(case.trust_score for case in self.cases) / len(self.cases),
            "avg_complaint_delay": sum(case.complaint_delay for case in self.cases) / len(self.cases),
            "avg_refund_count": sum(case.refund_count for case in self.cases) / len(self.cases),
            "perishable_ratio": sum(1 for case in self.cases if case.item_type.value == "perishable") / len(self.cases),
            "partial_delivery_proof_ratio": sum(
                1 for case in self.cases 
                if sum([case.otp_verified, case.delivery_photo, case.gps_confirmed]) == 2
            ) / len(self.cases),
            "action_distribution": {},
            "risk_factor_distribution": {
                "low_trust": 0,
                "multiple_refunds": 0,
                "delayed_complaint": 0,
                "missing_proof": 0,
                "high_value": 0
            }
        }
        
        # Action distribution
        for case in self.cases:
            action = case.correct_action.value
            patterns["action_distribution"][action] = patterns["action_distribution"].get(action, 0) + 1
        
        # Risk factor distribution
        for case in self.cases:
            if case.trust_score < 0.6:
                patterns["risk_factor_distribution"]["low_trust"] += 1
            if case.refund_count > 1:
                patterns["risk_factor_distribution"]["multiple_refunds"] += 1
            if case.complaint_delay > 5:
                patterns["risk_factor_distribution"]["delayed_complaint"] += 1
            if not case.otp_verified or not case.delivery_photo:
                patterns["risk_factor_distribution"]["missing_proof"] += 1
            if case.order_value > 1500:
                patterns["risk_factor_distribution"]["high_value"] += 1
        
        return patterns
    
    def run_single_task(self, case_id: str, agent_func) -> dict:
        """
        Run a single medium task with the provided agent.
        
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
        info_requested = False
        
        while not observation.done and steps < 8:  # Medium cases may need more steps
            action = agent_func(observation)
            action_taken = action.action.value
            
            if action.action.value == "REQUEST_INFO":
                info_requested = True
            
            observation, reward, done, info = self.env.step(action)
            total_reward += reward
            steps += 1
            
            if done:
                break
        
        # Get the case for comparison
        case = self.env.get_case_by_id(case_id)
        
        return {
            "case_id": case_id,
            "difficulty": "medium",
            "action_taken": action_taken,
            "correct_action": case.correct_action.value,
            "action_correct": action_taken == case.correct_action.value,
            "total_reward": total_reward,
            "steps_taken": steps,
            "info_requested": info_requested,
            "case_details": {
                "order_value": case.order_value,
                "item_type": case.item_type.value,
                "trust_score": case.trust_score,
                "refund_count": case.refund_count,
                "complaint_delay": case.complaint_delay,
                "risk_factors": self._identify_risk_factors(case)
            }
        }
    
    def get_investigation_recommendations(self) -> dict:
        """
        Get recommendations for which cases need investigation.
        
        Returns:
            Dictionary with investigation recommendations
        """
        recommendations = {
            "total_cases": len(self.cases),
            "investigation_recommended": 0,
            "investigation_cases": [],
            "reasons": {
                "high_risk_combination": [],
                "missing_critical_proof": [],
                "customer_history_concerns": [],
                "value_timing_mismatch": []
            }
        }
        
        for case in self.cases:
            action, needs_investigation = self._baseline_decision_rule(case)
            
            if needs_investigation:
                recommendations["investigation_recommended"] += 1
                recommendations["investigation_cases"].append(case.case_id)
                
                # Categorize reason
                if case.trust_score < 0.5 and case.refund_count > 1:
                    recommendations["reasons"]["high_risk_combination"].append(case.case_id)
                elif not case.otp_verified and not case.delivery_photo:
                    recommendations["reasons"]["missing_critical_proof"].append(case.case_id)
                elif case.refund_count > 2:
                    recommendations["reasons"]["customer_history_concerns"].append(case.case_id)
                elif case.order_value > 1500 and case.complaint_delay > 5:
                    recommendations["reasons"]["value_timing_mismatch"].append(case.case_id)
        
        return recommendations
