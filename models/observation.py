"""
Pydantic models for environment observations.
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal, Any
from datetime import datetime

from .case import DeliveryCase, ActionType


class Observation(BaseModel):
    """Environment observation representing the current state."""
    
    # Case information
    case: DeliveryCase = Field(..., description="Current delivery case")
    
    # Environment state
    step_count: int = Field(..., ge=0, description="Number of steps taken")
    max_steps: int = Field(..., ge=1, description="Maximum allowed steps")
    
    # Information request state
    info_requested: bool = Field(..., description="Whether additional info was requested")
    hidden_fields_revealed: bool = Field(..., description="Whether hidden fields are now visible")
    
    # Previous action and outcome
    previous_action: Optional[ActionType] = Field(None, description="Previous action taken")
    previous_reward: Optional[float] = Field(None, description="Reward from previous action")
    
    # Episode state
    done: bool = Field(..., description="Whether the episode is finished")
    episode_reward: float = Field(..., description="Total reward for the episode")
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.now, description="Observation timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ActionObservation(BaseModel):
    """Simplified observation for action selection."""
    
    case_id: str = Field(..., description="Case identifier")
    order_value: float = Field(..., description="Order value in INR")
    item_type: str = Field(..., description="Type of item")
    
    # Delivery verification
    otp_verified: bool = Field(..., description="OTP verification status")
    delivery_photo: bool = Field(..., description="Delivery photo status")
    gps_confirmed: bool = Field(..., description="GPS confirmation status")
    
    # Customer information
    refund_count: int = Field(..., description="Previous refund count")
    trust_score: float = Field(..., description="Customer trust score")
    complaint_delay: int = Field(..., description="Complaint delay in days")
    location_type: str = Field(..., description="Location type")
    
    # Hidden fields (only if revealed)
    customer_age_months: Optional[int] = Field(None, description="Customer age in months")
    previous_complaints: Optional[int] = Field(None, description="Previous complaint count")
    delivery_partner_rating: Optional[float] = Field(None, description="Delivery partner rating")
    
    # Context
    complaint_description: str = Field(..., description="Customer complaint")
    step_count: int = Field(..., description="Current step number")
    max_steps: int = Field(..., description="Maximum steps")
    info_requested: bool = Field(..., description="Whether info was requested")
    
    @classmethod
    def from_full_observation(cls, obs: Observation) -> "ActionObservation":
        """Create action observation from full observation."""
        case = obs.case
        
        # Determine which fields to include based on revelation status
        customer_age = case.customer_age_months if obs.hidden_fields_revealed else None
        prev_complaints = case.previous_complaints if obs.hidden_fields_revealed else None
        partner_rating = case.delivery_partner_rating if obs.hidden_fields_revealed else None
        
        return cls(
            case_id=case.case_id,
            order_value=case.order_value,
            item_type=case.item_type.value,
            otp_verified=case.otp_verified,
            delivery_photo=case.delivery_photo,
            gps_confirmed=case.gps_confirmed,
            refund_count=case.refund_count,
            trust_score=case.trust_score,
            complaint_delay=case.complaint_delay,
            location_type=case.location_type.value,
            customer_age_months=customer_age,
            previous_complaints=prev_complaints,
            delivery_partner_rating=partner_rating,
            complaint_description=case.complaint_description,
            step_count=obs.step_count,
            max_steps=obs.max_steps,
            info_requested=obs.info_requested
        )
