"""
Hard difficulty tasks for delivery environment.
"""
from typing import List
from models import DeliveryCase, DifficultyLevel
from env.delivery_env import DeliveryEnv


class HardTasks:
    """
    Hard difficulty tasks with complex, ambiguous scenarios.
    
    These cases have conflicting and contradictory evidence:
    - No delivery verification OR excellent customer history
    - High fraud indicators OR very high value items
    - Extreme complaint delays OR perfect customer records
    - Multiple red flags OR complete delivery proof
    - Require deep analysis and careful judgment
    - Often need escalation rather than automated decision
    """
    
    def __init__(self, env: DeliveryEnv):
        """
        Initialize hard tasks.
        
        Args:
            env: Delivery environment instance
        """
        self.env = env
        self.cases = self._get_hard_cases()
    
    def _get_hard_cases(self) -> List[DeliveryCase]:
        """Get all hard difficulty cases."""
        return self.env.get_cases_by_difficulty("hard")
    
    def get_task_descriptions(self) -> List[str]:
        """Get descriptions of all hard tasks."""
        descriptions = []
        
        for i, case in enumerate(self.cases, 1):
            desc = f"Task {i}: {case.case_id}\n"
            desc += f"Order Value: ₹{case.order_value:.2f} ({'HIGH' if case.order_value > 2000 else 'MEDIUM'})\n"
            desc += f"Item Type: {case.item_type.value}\n"
            desc += f"Customer Trust: {case.trust_score:.2f} (Age: {case.customer_age_months} months)\n"
            desc += f"Refund History: {case.refund_count} refunds, {case.previous_complaints} complaints\n"
            desc += f"Complaint Delay: {case.complaint_delay} days\n"
            desc += f"Complaint: {case.complaint_description}\n"
            desc += f"Delivery Proof: OTP={case.otp_verified}, Photo={case.delivery_photo}, GPS={case.gps_confirmed}\n"
            desc += f"Partner Rating: {case.delivery_partner_rating}/5.0\n"
            desc += f"Complexity Factors: {self._identify_complexity_factors(case)}\n"
            desc += f"Recommended Approach: {self._get_recommended_approach(case)}\n"
            desc += "---"
            descriptions.append(desc)
        
        return descriptions
    
    def _identify_complexity_factors(self, case: DeliveryCase) -> List[str]:
        """Identify complexity factors for a hard case."""
        factors = []
        
        # Extreme trust scores
        if case.trust_score >= 0.9:
            factors.append("Excellent customer history")
        elif case.trust_score <= 0.3:
            factors.append("Very low trust score")
        
        # Extreme refund patterns
        if case.refund_count >= 4:
            factors.append("Excessive refund history")
        elif case.refund_count == 0 and case.trust_score < 0.5:
            factors.append("New high-risk customer")
        
        # Extreme timing
        if case.complaint_delay >= 20:
            factors.append("Extremely delayed complaint")
        elif case.complaint_delay == 0 and case.trust_score < 0.4:
            factors.append("Immediate complaint from risky customer")
        
        # Value extremes
        if case.order_value >= 4000:
            factors.append("Very high value order")
        elif case.order_value < 200 and case.refund_count > 3:
            factors.append("Low value high fraud pattern")
        
        # Proof extremes
        if all([case.otp_verified, case.delivery_photo, case.gps_confirmed]) and case.trust_score < 0.3:
            factors.append("Complete proof but high fraud risk")
        elif not any([case.otp_verified, case.delivery_photo, case.gps_confirmed]) and case.trust_score > 0.9:
            factors.append("No proof but excellent customer")
        
        # Service quality issues
        if case.delivery_partner_rating < 3.0:
            factors.append("Poor delivery service quality")
        
        # Location complexity
        if case.location_type.value == "rural" and not case.gps_confirmed:
            factors.append("Rural location with tracking issues")
        
        return factors if factors else ["Standard complexity"]
    
    def _get_recommended_approach(self, case: DeliveryCase) -> str:
        """Get recommended approach for handling the case."""
        # Calculate complexity score
        complexity = 0
        
        # High value adds complexity
        if case.order_value > 3000:
            complexity += 2
        elif case.order_value > 1500:
            complexity += 1
        
        # Trust extremes add complexity
        if case.trust_score > 0.9 or case.trust_score < 0.3:
            complexity += 2
        
        # History extremes add complexity
        if case.refund_count > 3 or case.previous_complaints > 3:
            complexity += 2
        
        # Timing extremes add complexity
        if case.complaint_delay > 15 or (case.complaint_delay == 0 and case.trust_score < 0.4):
            complexity += 2
        
        # Proof contradictions add complexity
        complete_proof = all([case.otp_verified, case.delivery_photo, case.gps_confirmed])
        no_proof = not any([case.otp_verified, case.delivery_photo, case.gps_confirmed])
        
        if (complete_proof and case.trust_score < 0.3) or (no_proof and case.trust_score > 0.9):
            complexity += 3
        
        if complexity >= 7:
            return "Senior manager review required"
        elif complexity >= 5:
            return "Escalate to supervisor"
        elif complexity >= 3:
            return "Request additional investigation"
        else:
            return "Careful analysis with verification"
    
    def evaluate_baseline_performance(self) -> dict:
        """
        Evaluate baseline performance on hard tasks.
        
        Returns:
            Dictionary with baseline metrics
        """
        # Conservative baseline for hard cases
        correct_decisions = 0
        total_cases = len(self.cases)
        escalations = 0
        investigations = 0
        
        for case in self.cases:
            predicted_action, action_type = self._baseline_decision_rule(case)
            
            if action_type == "escalate":
                escalations += 1
            elif action_type == "investigate":
                investigations += 1
                # Assume investigation leads to correct decision for baseline
                predicted_action = case.correct_action
            
            if predicted_action == case.correct_action:
                correct_decisions += 1
        
        accuracy = correct_decisions / total_cases
        
        return {
            "total_cases": total_cases,
            "correct_decisions": correct_decisions,
            "accuracy": accuracy,
            "escalations": escalations,
            "investigations": investigations,
            "escalation_ratio": escalations / total_cases,
            "investigation_ratio": investigations / total_cases,
            "baseline_type": "conservative_hard"
        }
    
    def _baseline_decision_rule(self, case: DeliveryCase) -> tuple[str, str]:
        """
        Conservative decision rule for hard cases.
        
        Args:
            case: Delivery case to evaluate
            
        Returns:
            Tuple of (predicted_action, action_type)
        """
        # Calculate risk and complexity scores
        fraud_risk = self._calculate_fraud_risk(case)
        complexity_score = self._calculate_complexity_score(case)
        
        # Very high fraud risk -> reject
        if fraud_risk >= 8:
            return "REJECT_CLAIM", "reject"
        
        # Very high complexity or high value -> escalate
        if complexity_score >= 7 or case.order_value > 4000:
            return "ESCALATE", "escalate"
        
        # Medium-high complexity -> investigate
        if complexity_score >= 5 or fraud_risk >= 5:
            return "REQUEST_INFO", "investigate"
        
        # High value with some risk -> escalate
        if case.order_value > 2000 and fraud_risk >= 3:
            return "ESCALATE", "escalate"
        
        # Excellent customer with no proof -> investigate
        if case.trust_score > 0.9 and not any([case.otp_verified, case.delivery_photo, case.gps_confirmed]):
            return "REQUEST_INFO", "investigate"
        
        # Complete proof but very high fraud risk -> escalate
        if all([case.otp_verified, case.delivery_photo, case.gps_confirmed]) and fraud_risk >= 6:
            return "ESCALATE", "escalate"
        
        # Default conservative approach
        if case.order_value > 1500:
            return "ESCALATE", "escalate"
        else:
            return "REQUEST_INFO", "investigate"
    
    def _calculate_fraud_risk(self, case: DeliveryCase) -> int:
        """Calculate fraud risk score (0-10)."""
        risk = 0
        
        # Trust score (0-3 points)
        if case.trust_score < 0.2:
            risk += 3
        elif case.trust_score < 0.4:
            risk += 2
        elif case.trust_score < 0.6:
            risk += 1
        
        # Refund history (0-3 points)
        if case.refund_count > 4:
            risk += 3
        elif case.refund_count > 2:
            risk += 2
        elif case.refund_count > 0:
            risk += 1
        
        # Complaint history (0-2 points)
        if case.previous_complaints > 3:
            risk += 2
        elif case.previous_complaints > 1:
            risk += 1
        
        # Customer age (0-1 point)
        if case.customer_age_months < 3:
            risk += 1
        
        # Timing (0-1 point)
        if case.complaint_delay > 10:
            risk += 1
        
        return min(risk, 10)
    
    def _calculate_complexity_score(self, case: DeliveryCase) -> int:
        """Calculate complexity score (0-10)."""
        complexity = 0
        
        # Value complexity (0-2 points)
        if case.order_value > 4000:
            complexity += 2
        elif case.order_value > 2000:
            complexity += 1
        
        # Proof complexity (0-3 points)
        proof_count = sum([case.otp_verified, case.delivery_photo, case.gps_confirmed])
        if proof_count == 0:
            complexity += 3
        elif proof_count == 1:
            complexity += 2
        elif proof_count == 2:
            complexity += 1
        
        # Contradictory signals (0-3 points)
        if case.trust_score > 0.9 and proof_count < 2:
            complexity += 3  # Good customer, bad proof
        elif case.trust_score < 0.3 and proof_count > 2:
            complexity += 3  # Bad customer, good proof
        
        # Service quality (0-1 point)
        if case.delivery_partner_rating < 3.5:
            complexity += 1
        
        # Location complexity (0-1 point)
        if case.location_type.value == "rural":
            complexity += 1
        
        return min(complexity, 10)
    
    def get_case_by_index(self, index: int) -> DeliveryCase:
        """Get case by index (0-based)."""
        if 0 <= index < len(self.cases):
            return self.cases[index]
        raise IndexError(f"Index {index} out of range for {len(self.cases)} hard cases")
    
    def get_sample_cases(self, count: int = 3) -> List[DeliveryCase]:
        """Get sample hard cases for demonstration."""
        return self.cases[:count]
    
    def analyze_case_patterns(self) -> dict:
        """
        Analyze patterns in hard cases.
        
        Returns:
            Dictionary with pattern analysis
        """
        patterns = {
            "avg_order_value": sum(case.order_value for case in self.cases) / len(self.cases),
            "avg_trust_score": sum(case.trust_score for case in self.cases) / len(self.cases),
            "avg_complaint_delay": sum(case.complaint_delay for case in self.cases) / len(self.cases),
            "avg_refund_count": sum(case.refund_count for case in self.cases) / len(self.cases),
            "avg_customer_age": sum(case.customer_age_months for case in self.cases) / len(self.cases),
            "perishable_ratio": sum(1 for case in self.cases if case.item_type.value == "perishable") / len(self.cases),
            "high_value_ratio": sum(1 for case in self.cases if case.order_value > 2000) / len(self.cases),
            "no_proof_ratio": sum(
                1 for case in self.cases 
                if not any([case.otp_verified, case.delivery_photo, case.gps_confirmed])
            ) / len(self.cases),
            "complete_proof_ratio": sum(
                1 for case in self.cases 
                if all([case.otp_verified, case.delivery_photo, case.gps_confirmed])
            ) / len(self.cases),
            "action_distribution": {},
            "complexity_distribution": {
                "low": 0,  # 0-3
                "medium": 0,  # 4-6
                "high": 0,  # 7-10
                "very_high": 0  # 10+
            },
            "fraud_risk_distribution": {
                "low": 0,  # 0-3
                "medium": 0,  # 4-6
                "high": 0,  # 7-10
            }
        }
        
        # Action distribution
        for case in self.cases:
            action = case.correct_action.value
            patterns["action_distribution"][action] = patterns["action_distribution"].get(action, 0) + 1
        
        # Complexity and fraud risk distribution
        for case in self.cases:
            complexity = self._calculate_complexity_score(case)
            fraud_risk = self._calculate_fraud_risk(case)
            
            if complexity <= 3:
                patterns["complexity_distribution"]["low"] += 1
            elif complexity <= 6:
                patterns["complexity_distribution"]["medium"] += 1
            elif complexity <= 10:
                patterns["complexity_distribution"]["high"] += 1
            else:
                patterns["complexity_distribution"]["very_high"] += 1
            
            if fraud_risk <= 3:
                patterns["fraud_risk_distribution"]["low"] += 1
            elif fraud_risk <= 6:
                patterns["fraud_risk_distribution"]["medium"] += 1
            else:
                patterns["fraud_risk_distribution"]["high"] += 1
        
        return patterns
    
    def run_single_task(self, case_id: str, agent_func) -> dict:
        """
        Run a single hard task with the provided agent.
        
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
        
        while not observation.done and steps < 10:  # Hard cases may need many steps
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
            "difficulty": "hard",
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
                "customer_age_months": case.customer_age_months,
                "complexity_factors": self._identify_complexity_factors(case),
                "fraud_risk_score": self._calculate_fraud_risk(case),
                "complexity_score": self._calculate_complexity_score(case),
                "recommended_approach": self._get_recommended_approach(case)
            }
        }
    
    def get_escalation_recommendations(self) -> dict:
        """
        Get recommendations for which cases need escalation.
        
        Returns:
            Dictionary with escalation recommendations
        """
        recommendations = {
            "total_cases": len(self.cases),
            "escalation_recommended": 0,
            "senior_manager_required": 0,
            "supervisor_required": 0,
            "escalation_cases": {
                "senior_manager": [],
                "supervisor": []
            },
            "reasons": {
                "very_high_value": [],
                "extreme_fraud_risk": [],
                "complex_contradictions": [],
                "service_quality_issues": []
            }
        }
        
        for case in self.cases:
            approach = self._get_recommended_approach(case)
            fraud_risk = self._calculate_fraud_risk(case)
            complexity = self._calculate_complexity_score(case)
            
            if "Senior manager" in approach:
                recommendations["senior_manager_required"] += 1
                recommendations["escalation_recommended"] += 1
                recommendations["escalation_cases"]["senior_manager"].append(case.case_id)
                
                # Categorize reason
                if case.order_value > 4000:
                    recommendations["reasons"]["very_high_value"].append(case.case_id)
                elif fraud_risk >= 8:
                    recommendations["reasons"]["extreme_fraud_risk"].append(case.case_id)
                else:
                    recommendations["reasons"]["complex_contradictions"].append(case.case_id)
            
            elif "supervisor" in approach:
                recommendations["supervisor_required"] += 1
                recommendations["escalation_recommended"] += 1
                recommendations["escalation_cases"]["supervisor"].append(case.case_id)
                
                if case.delivery_partner_rating < 3.0:
                    recommendations["reasons"]["service_quality_issues"].append(case.case_id)
        
        return recommendations
