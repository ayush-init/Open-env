"""
Core OpenEnv implementation for Last-Mile Delivery Issue Resolver.
"""
import json
import random
from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path

from models import (
    Observation, Action, DeliveryCase, CaseDataset, 
    ActionType, RewardBreakdown, RewardComponents, RewardConfig
)


class DeliveryEnv:
    """
    OpenEnv environment for Last-Mile Delivery Issue Resolution.
    
    This environment simulates real-world delivery complaint scenarios
    where AI agents must make intelligent decisions about refunds,
    replacements, redelivery, escalations, or claim rejections.
    """
    
    def __init__(
        self,
        data_path: Optional[str] = None,
        max_steps: int = 3,
        reward_config: Optional[RewardConfig] = None,
        seed: Optional[int] = None
    ):
        """
        Initialize the delivery environment.
        
        Args:
            data_path: Path to the cases dataset JSON file
            max_steps: Maximum number of steps per episode
            reward_config: Custom reward configuration
            seed: Random seed for reproducibility
        """
        self.max_steps = max_steps
        self.reward_config = reward_config or RewardConfig()
        
        # Set random seed
        if seed is not None:
            random.seed(seed)
        
        # Load dataset
        self.data_path = data_path or self._get_default_data_path()
        self.dataset = self._load_dataset()
        
        # Environment state
        self.current_case: Optional[DeliveryCase] = None
        self.current_step: int = 0
        self.episode_reward: float = 0.0
        self.info_requested: bool = False
        self.hidden_fields_revealed: bool = False
        self.previous_action: Optional[ActionType] = None
        self.previous_reward: Optional[float] = None
        self.episode_done: bool = False
        
        # History tracking
        self.action_history: List[ActionType] = []
        self.reward_history: List[float] = []
        
    def _get_default_data_path(self) -> str:
        """Get default path to the dataset."""
        current_dir = Path(__file__).parent.parent
        return str(current_dir / "data" / "cases.json")
    
    def _load_dataset(self) -> CaseDataset:
        """Load the delivery cases dataset."""
        with open(self.data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        cases = [DeliveryCase(**case_data) for case_data in data["cases"]]
        return CaseDataset(cases=cases)
    
    def reset(self, case_id: Optional[str] = None, difficulty: Optional[str] = None) -> Observation:
        """
        Reset the environment for a new episode.
        
        Args:
            case_id: Specific case ID to use (if None, random case)
            difficulty: Filter cases by difficulty (easy/medium/hard)
            
        Returns:
            Initial observation
        """
        # Select case
        if case_id:
            self.current_case = self.dataset.get_case_by_id(case_id)
            if not self.current_case:
                raise ValueError(f"Case not found: {case_id}")
        else:
            # Filter by difficulty if specified
            available_cases = self.dataset.cases
            if difficulty:
                from ..models import DifficultyLevel
                difficulty_enum = DifficultyLevel(difficulty.lower())
                available_cases = self.dataset.get_cases_by_difficulty(difficulty_enum)
            
            self.current_case = random.choice(available_cases)
        
        # Reset environment state
        self.current_step = 0
        self.episode_reward = 0.0
        self.info_requested = False
        self.hidden_fields_revealed = False
        self.previous_action = None
        self.previous_reward = None
        self.episode_done = False
        self.action_history = []
        self.reward_history = []
        
        return self._get_observation()
    
    def step(self, action: Action) -> Tuple[Observation, float, bool, Dict[str, Any]]:
        """
        Execute one step in the environment.
        
        Args:
            action: The action to take
            
        Returns:
            Tuple of (observation, reward, done, info)
        """
        if self.episode_done:
            raise RuntimeError("Episode is done. Call reset() to start a new episode.")
        
        # Update step counter
        self.current_step += 1
        
        # Process the action
        reward, done, info = self._process_action(action)
        
        # Update history
        self.action_history.append(action.action)
        self.reward_history.append(reward)
        self.previous_action = action.action
        self.previous_reward = reward
        self.episode_reward += reward
        self.episode_done = done
        
        # Get updated observation
        observation = self._get_observation()
        
        return observation, reward, done, info
    
    def _process_action(self, action: Action) -> Tuple[float, bool, Dict[str, Any]]:
        """Process the action and calculate reward."""
        info = {
            "action_taken": action.action.value,
            "reason": action.reason,
            "message": action.message
        }
        
        # Handle REQUEST_INFO action
        if action.action == ActionType.REQUEST_INFO:
            return self._handle_info_request(action, info)
        
        # Handle final actions
        reward_breakdown = self._calculate_reward(action)
        done = True
        
        # Update info with reward breakdown
        info.update({
            "reward_breakdown": reward_breakdown.dict(),
            "correct_action": self.current_case.correct_action.value,
            "case_difficulty": self.current_case.difficulty.value
        })
        
        return reward_breakdown.total_reward, done, info
    
    def _handle_info_request(self, action: Action, info: Dict[str, Any]) -> Tuple[float, bool, Dict[str, Any]]:
        """Handle REQUEST_INFO action."""
        if self.info_requested:
            # Penalty for multiple info requests
            reward = -0.1
            info["warning"] = "Multiple info requests detected"
            return reward, False, info
        
        # Reveal hidden fields
        self.info_requested = True
        self.hidden_fields_revealed = True
        
        # Partial reward for appropriate investigation
        reward = 0.1
        info["hidden_fields_revealed"] = True
        info["customer_age_months"] = self.current_case.customer_age_months
        info["previous_complaints"] = self.current_case.previous_complaints
        info["delivery_partner_rating"] = self.current_case.delivery_partner_rating
        
        return reward, False, info
    
    def _calculate_reward(self, action: Action) -> RewardBreakdown:
        """Calculate detailed reward for the action."""
        components = RewardComponents()
        
        # Check if action is correct
        action_correct = action.action == self.current_case.correct_action
        if action_correct:
            components.correct_action_score = self.reward_config.correct_action_weight
        else:
            components.wrong_decision_penalty = self.reward_config.wrong_decision_penalty
        
        # Safe decision bonus
        if action.action == ActionType.ESCALATE:
            components.safe_decision_score = self.reward_config.safe_decision_weight
        
        # Investigation bonus
        if self.info_requested and action_correct:
            components.investigation_score = self.reward_config.investigation_weight
        
        # High-cost penalty
        if not action_correct and self.current_case.order_value > self.reward_config.high_cost_threshold:
            additional_penalty = self.reward_config.wrong_decision_penalty * (self.reward_config.high_cost_penalty_multiplier - 1)
            components.high_cost_penalty = additional_penalty
        
        # Loop penalty
        if self.current_step > self.reward_config.max_steps_before_penalty:
            components.loop_penalty = (self.current_step - self.reward_config.max_steps_before_penalty) * self.reward_config.loop_penalty_per_step
        
        # Reasoning quality (simplified evaluation)
        reasoning_quality = self._evaluate_reasoning(action.reason)
        components.reasoning_score = reasoning_quality * self.reward_config.reasoning_weight
        
        # Message quality (simplified evaluation)
        message_quality = self._evaluate_message(action.message)
        components.message_score = message_quality * self.reward_config.message_weight
        
        # Create breakdown
        breakdown = RewardBreakdown(
            total_reward=components.calculate_total(),
            components=components,
            action_correct=action_correct,
            reasoning_quality=reasoning_quality,
            message_quality=message_quality,
            cost_impact=self._get_cost_impact(),
            fraud_risk_assessed=self._assess_fraud_risk_in_reasoning(action.reason),
            calculation_details={
                "step_count": self.current_step,
                "info_requested": self.info_requested,
                "order_value": self.current_case.order_value
            }
        )
        
        return breakdown
    
    def _evaluate_reasoning(self, reason: str) -> float:
        """Evaluate reasoning quality (0-1)."""
        score = 0.0
        reason_lower = reason.lower()
        
        # Check for key decision factors
        decision_factors = [
            "fraud", "trust", "refund", "cost", "value", "delay", 
            "proof", "verification", "risk", "history", "pattern"
        ]
        
        mentioned_factors = sum(1 for factor in decision_factors if factor in reason_lower)
        score += min(mentioned_factors * 0.1, 0.4)
        
        # Check for logical structure
        if "because" in reason_lower or "since" in reason_lower or "due to" in reason_lower:
            score += 0.2
        
        # Check for specific references to case data
        if any(word in reason_lower for word in ["₹", "rs", "rupee", "inr"]):
            score += 0.1
        
        if "day" in reason_lower or "delay" in reason_lower:
            score += 0.1
        
        # Length and completeness
        if len(reason) > 50:
            score += 0.1
        
        return min(score, 1.0)
    
    def _evaluate_message(self, message: str) -> float:
        """Evaluate message quality (0-1)."""
        score = 0.0
        message_lower = message.lower()
        
        # Professionalism
        professional_words = ["thank", "apologize", "sorry", "appreciate", "understand", "assist"]
        if any(word in message_lower for word in professional_words):
            score += 0.3
        
        # Clarity and action orientation
        action_words = ["refund", "replace", "redeliver", "escalate", "process", "resolve"]
        if any(word in message_lower for word in action_words):
            score += 0.3
        
        # Timeline information
        time_words = ["within", "business days", "soon", "immediately", "promptly"]
        if any(word in message_lower for word in time_words):
            score += 0.2
        
        # Appropriate length
        if 30 <= len(message) <= 300:
            score += 0.2
        
        return min(score, 1.0)
    
    def _get_cost_impact(self) -> str:
        """Determine cost impact level."""
        if self.current_case.order_value > 2000:
            return "high"
        elif self.current_case.order_value > 500:
            return "medium"
        else:
            return "low"
    
    def _assess_fraud_risk_in_reasoning(self, reason: str) -> bool:
        """Check if fraud risk was properly assessed in reasoning."""
        reason_lower = reason.lower()
        fraud_indicators = ["fraud", "risk", "suspicious", "pattern", "history", "trust"]
        return any(indicator in reason_lower for indicator in fraud_indicators)
    
    def _get_observation(self) -> Observation:
        """Get current observation."""
        return Observation(
            case=self.current_case,
            step_count=self.current_step,
            max_steps=self.max_steps,
            info_requested=self.info_requested,
            hidden_fields_revealed=self.hidden_fields_revealed,
            previous_action=self.previous_action,
            previous_reward=self.previous_reward,
            done=self.episode_done,
            episode_reward=self.episode_reward
        )
    
    def state(self) -> Dict[str, Any]:
        """Get current internal state."""
        return {
            "current_case_id": self.current_case.case_id if self.current_case else None,
            "current_step": self.current_step,
            "episode_reward": self.episode_reward,
            "info_requested": self.info_requested,
            "hidden_fields_revealed": self.hidden_fields_revealed,
            "episode_done": self.episode_done,
            "action_history": [action.value for action in self.action_history],
            "reward_history": self.reward_history
        }
    
    def get_case_by_id(self, case_id: str) -> Optional[DeliveryCase]:
        """Get a specific case by ID."""
        return self.dataset.get_case_by_id(case_id)
    
    def get_cases_by_difficulty(self, difficulty: str) -> List[DeliveryCase]:
        """Get cases filtered by difficulty."""
        from ..models import DifficultyLevel
        difficulty_enum = DifficultyLevel(difficulty.lower())
        return self.dataset.get_cases_by_difficulty(difficulty_enum)
    
    def get_all_cases(self) -> List[DeliveryCase]:
        """Get all cases in the dataset."""
        return self.dataset.cases.copy()
    
    def get_dataset_stats(self) -> Dict[str, Any]:
        """Get dataset statistics."""
        cases = self.dataset.cases
        return {
            "total_cases": len(cases),
            "easy_cases": len([c for c in cases if c.difficulty.value == "easy"]),
            "medium_cases": len([c for c in cases if c.difficulty.value == "medium"]),
            "hard_cases": len([c for c in cases if c.difficulty.value == "hard"]),
            "avg_order_value": sum(c.order_value for c in cases) / len(cases),
            "perishable_ratio": len([c for c in cases if c.item_type.value == "perishable"]) / len(cases),
            "urban_ratio": len([c for c in cases if c.location_type.value == "urban"]) / len(cases)
        }
