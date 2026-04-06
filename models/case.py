"""
Pydantic models for delivery case data.
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional
from enum import Enum


class ItemType(str, Enum):
    NORMAL = "normal"
    PERISHABLE = "perishable"


class LocationType(str, Enum):
    URBAN = "urban"
    RURAL = "rural"


class ActionType(str, Enum):
    REFUND = "REFUND"
    REPLACE = "REPLACE"
    REDELIVER = "REDELIVER"
    ESCALATE = "ESCALATE"
    REJECT_CLAIM = "REJECT_CLAIM"
    REQUEST_INFO = "REQUEST_INFO"


class DifficultyLevel(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class DeliveryCase(BaseModel):
    """Represents a delivery complaint case."""
    
    case_id: str = Field(..., description="Unique identifier for the case")
    
    # Basic order information
    order_value: float = Field(..., ge=0, description="Order value in INR")
    item_type: ItemType = Field(..., description="Type of item ordered")
    
    # Delivery verification
    otp_verified: bool = Field(..., description="Whether OTP was verified")
    delivery_photo: bool = Field(..., description="Whether delivery photo was taken")
    gps_confirmed: bool = Field(..., description="Whether GPS location was confirmed")
    
    # Customer history and trust
    refund_count: int = Field(..., ge=0, description="Number of previous refunds")
    trust_score: float = Field(..., ge=0, le=1, description="Customer trust score (0-1)")
    
    # Complaint details
    complaint_delay: int = Field(..., ge=0, description="Days between delivery and complaint")
    location_type: LocationType = Field(..., description="Delivery location type")
    
    # Hidden fields (revealed only when requested)
    customer_age_months: Optional[int] = Field(None, ge=0, description="Customer age in months")
    previous_complaints: Optional[int] = Field(None, ge=0, description="Number of previous complaints")
    delivery_partner_rating: Optional[float] = Field(None, ge=0, le=5, description="Delivery partner rating")
    
    # Ground truth for evaluation
    correct_action: ActionType = Field(..., description="The correct action for this case")
    difficulty: DifficultyLevel = Field(..., description="Difficulty level of the case")
    
    # Additional context
    complaint_description: str = Field(..., description="Customer's complaint description")
    
    class Config:
        use_enum_values = True


class CaseDataset(BaseModel):
    """Collection of delivery cases."""
    
    cases: list[DeliveryCase] = Field(..., description="List of delivery cases")
    
    def get_cases_by_difficulty(self, difficulty: DifficultyLevel) -> list[DeliveryCase]:
        """Get cases filtered by difficulty level."""
        return [case for case in self.cases if case.difficulty == difficulty]
    
    def get_case_by_id(self, case_id: str) -> Optional[DeliveryCase]:
        """Get a specific case by ID."""
        for case in self.cases:
            if case.case_id == case_id:
                return case
        return None
