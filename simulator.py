"""
Patient vital and ambulance location simulator.
Generates random but realistic vitals and detects alerts.
"""
import random
from datetime import datetime
from typing import List, Tuple

from app.config import settings
from app.triage import triage
from app.models import AlertPayload, AmbulanceLocation, ConditionStatus, VitalPayload


# Seed data for deterministic demo
PATIENT_NAMES = [
    "John Smith", "Maria Garcia", "Robert Chen", "Emma Wilson",
    "James Brown", "Sophie Martin", "David Lee", "Anna Kumar",
]
AMBULANCE_IDS = ["AMB-01", "AMB-02", "AMB-03", "AMB-04"]

# Map center
MAP_CENTER_LAT = 12.9716
MAP_CENTER_LNG = 77.5946


# -------------------------------------------------------
def _condition_from_vitals(hr: int, spo2: int, bp_sys: int, bp_dia: int) -> ConditionStatus:
    if spo2 < 90 or hr > 120 or hr < 50 or bp_sys < 90 or bp_dia < 60:
        return ConditionStatus.CRITICAL
    return ConditionStatus.STABLE


# -------------------------------------------------------
def _check_alerts(
    patient_id: str, patient_name: str, ambulance_id: str,
    hr: int, spo2: int, bp_sys: int, bp_dia: int,
) -> List[AlertPayload]:

    alerts: List[AlertPayload] = []
    now = datetime.utcnow()

    if spo2 < 92:
        alerts.append(AlertPayload(
            alert_type="low_oxygen",
            patient_id=patient_id,
            patient_name=patient_name,
            ambulance_id=ambulance_id,
            message=f"SpO2 critically low: {spo2}%",
            severity="critical" if spo2 < 88 else "warning",
            timestamp=now,
        ))

    if hr > 110:
        alerts.append(AlertPayload(
            alert_type="high_heart_rate",
            patient_id=patient_id,
            patient_name=patient_name,
            ambulance_id=ambulance_id,
            message=f"Heart rate elevated: {hr} bpm",
            severity="critical" if hr > 130 else "warning",
            timestamp=now,
        ))

    if bp_sys < 95 or bp_dia < 60:
        alerts.append(AlertPayload(
            alert_type="low_bp",
            patient_id=patient_id,
            patient_name=patient_name,
            ambulance_id=ambulance_id,
            message=f"Low BP: {bp_sys}/{bp_dia} mmHg",
            severity="critical" if bp_sys < 85 else "warning",
            timestamp=now,
        ))

    return alerts


# -------------------------------------------------------
def generate_vitals(
    patient_index: int,
    latency_ms: float,
) -> Tuple[VitalPayload, List[AlertPayload]]:

    pid = f"P{1000 + patient_index}"
    name = PATIENT_NAMES[patient_index % len(PATIENT_NAMES)]
    age = random.randint(25, 75)
    amb_id = AMBULANCE_IDS[patient_index % len(AMBULANCE_IDS)]

    # Random vitals
    if random.random() < 0.15:
        hr = random.randint(95, 145)
        spo2 = random.randint(82, 91)
        bp_sys = random.randint(85, 98)
        bp_dia = random.randint(55, 65)
    else:
        hr = random.randint(65, 95)
        spo2 = random.randint(94, 100)
        bp_sys = random.randint(110, 135)
        bp_dia = random.randint(70, 85)

    condition = _condition_from_vitals(hr, spo2, bp_sys, bp_dia)

    payload = VitalPayload(
        patient_id=pid,
        patient_name=name,
        age=age,
        ambulance_id=amb_id,
        heart_rate=hr,
        spo2=spo2,
        bp_systolic=bp_sys,
        bp_diastolic=bp_dia,
        condition=condition,
        timestamp=datetime.utcnow(),
        latency_ms=round(latency_ms, 2),
    )

    # -------- TRIAGE INTEGRATION ----------
    triage_result = triage(
        patient_id=pid,
        heart_rate=hr,
        spo2=spo2,
        systolic_bp=bp_sys,
        diastolic_bp=bp_dia,
        temp=None
    )

    # Attach if model allows
    if hasattr(payload, "__dict__"):
        payload.__dict__["triage_status"] = triage_result["status"]
        payload.__dict__["severity_score"] = triage_result["severity_score"]
        payload.__dict__["triage_explanation"] = triage_result["explanation"]

    # --------------------------------------

    alerts = _check_alerts(pid, name, amb_id, hr, spo2, bp_sys, bp_dia)
    return payload, alerts


# -------------------------------------------------------
_ambulance_positions: dict[str, Tuple[float, float]] = {}


def get_ambulance_positions() -> List[AmbulanceLocation]:

    out: List[AmbulanceLocation] = []

    for i, amb_id in enumerate(AMBULANCE_IDS[: settings.num_ambulances]):

        if amb_id not in _ambulance_positions:
            _ambulance_positions[amb_id] = (
                MAP_CENTER_LAT + (random.random() - 0.5) * 0.05,
                MAP_CENTER_LNG + (random.random() - 0.5) * 0.05,
            )

        lat, lng = _ambulance_positions[amb_id]

        lat += 0.0003 * (1 + 0.5 * (i % 3))
        lng += 0.0002 * (1 + 0.3 * ((i + 1) % 2))

        _ambulance_positions[amb_id] = (lat, lng)

        pid = f"P{1000 + (i % settings.num_patients)}"
        name = PATIENT_NAMES[i % len(PATIENT_NAMES)]

        out.append(AmbulanceLocation(
            ambulance_id=amb_id,
            lat=round(lat, 6),
            lng=round(lng, 6),
            patient_id=pid,
            patient_name=name,
            condition=None,
        ))

    return out
