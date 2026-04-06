"""
Pydantic models for agent actions.
"""
from pydantic import BaseModel, Field, validator
from typing import Literal, Optional
from .case import ActionType


class Action(BaseModel):
    """Agent action representing a decision."""
    
    action: ActionType = Field(..., description="The action to take")
    reason: str = Field(..., min_length=10, max_length=500, description="Reasoning for the action")
    message: str = Field(..., min_length=20, max_length=1000, description="Customer-facing message")
    
    @validator('reason')
    def validate_reason(cls, v):
        """Ensure reason provides meaningful explanation."""
        if len(v.strip()) < 10:
            raise ValueError("Reason must be at least 10 characters long")
        return v.strip()
    
    @validator('message')
    def validate_message(cls, v):
        """Ensure message is professional and appropriate."""
        if len(v.strip()) < 20:
            raise ValueError("Message must be at least 20 characters long")
        
        # Check for basic professionalism
        forbidden_words = ['damn', 'hell', 'stupid', 'idiot', 'dumb']
        lower_msg = v.lower()
        for word in forbidden_words:
            if word in lower_msg:
                raise ValueError(f"Message contains unprofessional language: {word}")
        
        return v.strip()
    
    class Config:
        use_enum_values = True


class ActionResult(BaseModel):
    """Result of executing an action."""
    
    success: bool = Field(..., description="Whether the action was successfully executed")
    action: Action = Field(..., description="The action that was executed")
    error_message: Optional[str] = Field(None, description="Error message if action failed")
    
    # Execution details
    processing_time_ms: Optional[float] = Field(None, description="Time taken to process action")
    validation_warnings: list[str] = Field(default_factory=list, description="Validation warnings")


class ActionRequest(BaseModel):
    """Request format for agent actions."""
    
    action: str = Field(..., description="Action type as string")
    reason: str = Field(..., description="Reasoning for the action")
    message: str = Field(..., description="Customer-facing message")
    
    def to_action(self) -> Action:
        """Convert to Action model with validation."""
        try:
            action_type = ActionType(self.action.upper())
        except ValueError:
            raise ValueError(f"Invalid action: {self.action}. Must be one of {[a.value for a in ActionType]}")
        
        return Action(
            action=action_type,
            reason=self.reason,
            message=self.message
        )


class ActionResponse(BaseModel):
    """Response format for action execution."""
    
    observation: dict = Field(..., description="Updated observation")
    reward: float = Field(..., description="Reward for the action")
    done: bool = Field(..., description="Whether episode is finished")
    info: dict = Field(default_factory=dict, description="Additional information")
    
    # Execution metadata
    step_count: int = Field(..., description="Current step count")
    total_reward: float = Field(..., description="Total reward so far")
    episode_complete: bool = Field(..., description="Whether episode is complete")
