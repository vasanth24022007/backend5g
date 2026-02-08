"""
Pydantic models for WebSocket payloads and API.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ConditionStatus(str, Enum):
    STABLE = "stable"
    CRITICAL = "critical"


class VitalPayload(BaseModel):
    """Single vital update sent over WebSocket."""
    patient_id: str
    patient_name: str
    age: int
    ambulance_id: str
    heart_rate: int = Field(..., ge=0, le=250)
    spo2: int = Field(..., ge=0, le=100)
    bp_systolic: int = Field(..., ge=50, le=250)
    bp_diastolic: int = Field(..., ge=30, le=150)
    condition: ConditionStatus
    timestamp: datetime
    latency_ms: Optional[float] = None  # Set by backend for demo


class AmbulanceLocation(BaseModel):
    """Ambulance position for map."""
    ambulance_id: str
    lat: float
    lng: float
    patient_id: Optional[str] = None
    patient_name: Optional[str] = None
    condition: Optional[ConditionStatus] = None


class AlertPayload(BaseModel):
    """Alert raised by backend (low O2, high HR, low BP)."""
    alert_type: str  # "low_oxygen" | "high_heart_rate" | "low_bp"
    patient_id: str
    patient_name: str
    ambulance_id: str
    message: str
    severity: str  # "warning" | "critical"
    timestamp: datetime
