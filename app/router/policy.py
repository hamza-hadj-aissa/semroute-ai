from enum import Enum

from pydantic import BaseModel


class ComplexityLevel(str, Enum):
    LOW = "low"       # Route to Tiny Model
    MEDIUM = "medium"  # Route to Small Model
    HIGH = "high"     # Route to Cloud


class RoutingDecision(BaseModel):
    level: ComplexityLevel
    score: float
    reason: str
