"""
Triage engine
-------------
Analyzes vital signs and produces risk classification and severity score.
Used by simulator/backend before sending data to frontend.
"""

from typing import Dict, Optional


# -----------------------------------------------------
# Text-based triage explanation (optional helper)
# -----------------------------------------------------
def triage_engine(vitals: Dict[str, Optional[float]]) -> str:
    """
    Returns human-readable medical interpretation.
    """

    hr = vitals.get("HR")
    spo2 = vitals.get("SpO2")
    temp = vitals.get("Temp")

    if hr is None or spo2 is None:
        return "Sensor fault detected"

    if spo2 < 90 and hr > 110:
        return "Critical: Possible hypoxemia"

    if temp is not None and temp > 38 and hr > 100:
        return "Warning: Possible infection"

    return "Normal"


# -----------------------------------------------------
# Structured scoring used by backend/frontend
# -----------------------------------------------------
def triage(
    patient_id: str,
    heart_rate: Optional[int],
    spo2: Optional[int],
    systolic_bp: Optional[int],
    diastolic_bp: Optional[int],
    temp: Optional[float] = None
) -> Dict:
    """
    Returns risk classification + severity score
    """

    # Default safe values
    hr = heart_rate or 0
    oxygen = spo2 or 0

    # Risk evaluation
    if hr > 110 and oxygen < 94:
        status = "HIGH RISK"
        score = 80

    elif hr > 100 or oxygen < 95:
        status = "MODERATE RISK"
        score = 50

    else:
        status = "STABLE"
        score = 10

    # Optional explanation text
    explanation = triage_engine({
        "HR": hr,
        "SpO2": oxygen,
        "Temp": temp
    })

    return {
        "patient_id": patient_id,
        "status": status,
        "severity_score": score,
        "explanation": explanation
    }
