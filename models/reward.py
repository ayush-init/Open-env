"""
Pydantic models for reward calculation and evaluation.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum

from .case import ActionType


class RewardComponents(BaseModel):
    """Components that make up the total reward."""
    
    # Positive components
    correct_action_score: float = Field(0.0, ge=0, le=0.6, description="Score for correct action")
    safe_decision_score: float = Field(0.0, ge=0, le=0.4, description="Score for safe decision")
    reasoning_score: float = Field(0.0, ge=0, le=0.2, description="Score for good reasoning")
    message_score: float = Field(0.0, ge=0, le=0.2, description="Score for good message")
    investigation_score: float = Field(0.0, ge=0, le=0.1, description="Score for proper investigation")
    
    # Negative components
    wrong_decision_penalty: float = Field(0.0, ge=0, le=0.5, description="Penalty for wrong decision")
    high_cost_penalty: float = Field(0.0, ge=0, le=0.3, description="Penalty for high-cost mistakes")
    loop_penalty: float = Field(0.0, ge=0, le=0.2, description="Penalty for infinite loops")
    
    def calculate_total(self) -> float:
        """Calculate total reward from components."""
        positive = (
            self.correct_action_score + 
            self.safe_decision_score + 
            self.reasoning_score + 
            self.message_score + 
            self.investigation_score
        )
        
        negative = (
            self.wrong_decision_penalty + 
            self.high_cost_penalty + 
            self.loop_penalty
        )
        
        total = positive - negative
        return max(0.0, min(1.0, total))  # Clamp between 0 and 1


class RewardBreakdown(BaseModel):
    """Detailed breakdown of reward calculation."""
    
    total_reward: float = Field(..., ge=0, le=1, description="Total reward (0-1)")
    components: RewardComponents = Field(..., description="Reward components")
    
    # Evaluation details
    action_correct: bool = Field(..., description="Whether action was correct")
    reasoning_quality: float = Field(..., ge=0, le=1, description="Quality of reasoning (0-1)")
    message_quality: float = Field(..., ge=0, le=1, description="Quality of message (0-1)")
    
    # Cost analysis
    cost_impact: str = Field(..., description="Cost impact level (low/medium/high)")
    fraud_risk_assessed: bool = Field(..., description="Whether fraud risk was properly assessed")
    
    # Metadata
    calculation_details: Dict[str, Any] = Field(default_factory=dict, description="Additional calculation details")


class GraderMetrics(BaseModel):
    """Metrics for grading agent performance."""
    
    # Action accuracy
    action_accuracy: float = Field(..., ge=0, le=1, description="Accuracy of actions")
    
    # Reasoning quality
    reasoning_avg_score: float = Field(..., ge=0, le=1, description="Average reasoning score")
    reasoning_contains_fraud_analysis: float = Field(..., ge=0, le=1, description="Fraction with fraud analysis")
    reasoning_contains_cost_analysis: float = Field(..., ge=0, le=1, description="Fraction with cost analysis")
    
    # Message quality
    message_avg_score: float = Field(..., ge=0, le=1, description="Average message score")
    message_professionalism: float = Field(..., ge=0, le=1, description="Message professionalism score")
    
    # Decision patterns
    refund_rate: float = Field(..., ge=0, le=1, description="Rate of refund decisions")
    escalate_rate: float = Field(..., ge=0, le=1, description="Rate of escalation decisions")
    reject_rate: float = Field(..., ge=0, le=1, description="Rate of claim rejection")
    
    # Investigation behavior
    info_request_rate: float = Field(..., ge=0, le=1, description="Rate of info requests")
    appropriate_investigation: float = Field(..., ge=0, le=1, description="Appropriate investigation rate")
    
    # Performance by difficulty
    easy_score: float = Field(..., ge=0, le=1, description="Average score on easy cases")
    medium_score: float = Field(..., ge=0, le=1, description="Average score on medium cases")
    hard_score: float = Field(..., ge=0, le=1, description="Average score on hard cases")
    
    # Overall metrics
    overall_score: float = Field(..., ge=0, le=1, description="Overall performance score")
    total_cases: int = Field(..., ge=0, description="Total number of cases evaluated")


class RewardConfig(BaseModel):
    """Configuration for reward calculation."""
    
    # Weight settings
    correct_action_weight: float = Field(0.6, ge=0, le=1, description="Weight for correct action")
    safe_decision_weight: float = Field(0.4, ge=0, le=1, description="Weight for safe decisions")
    reasoning_weight: float = Field(0.2, ge=0, le=1, description="Weight for reasoning quality")
    message_weight: float = Field(0.2, ge=0, le=1, description="Weight for message quality")
    investigation_weight: float = Field(0.1, ge=0, le=1, description="Weight for investigation")
    
    # Penalty settings
    wrong_decision_penalty: float = Field(0.5, ge=0, le=1, description="Penalty for wrong decisions")
    high_cost_penalty_multiplier: float = Field(2.0, ge=1, le=5, description="Multiplier for high-cost mistakes")
    loop_penalty_per_step: float = Field(0.1, ge=0, le=1, description="Penalty per loop step")
    
    # Thresholds
    high_cost_threshold: float = Field(1000.0, ge=0, description="Order value threshold for high cost")
    fraud_risk_threshold: float = Field(0.3, ge=0, le=1, description="Trust score threshold for fraud risk")
    max_steps_before_penalty: int = Field(3, ge=1, description="Max steps before loop penalty")
