"""Map V2X sample telemetry to the SHIFT2SDV cloud-message document."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any


def _timestamp_to_unix_seconds(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("timestamp must be an ISO-8601 string or a Unix number")
    if isinstance(value, (int, float)):
        timestamp = float(value)
    elif isinstance(value, str):
        normalized = value.strip()
        if not normalized:
            raise ValueError("timestamp must not be empty")
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise ValueError("timestamp must be valid ISO-8601") from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        timestamp = parsed.timestamp()
    else:
        raise ValueError("timestamp must be an ISO-8601 string or a Unix number")

    if not math.isfinite(timestamp) or timestamp <= 0:
        raise ValueError("timestamp must be a positive finite Unix time")
    return timestamp


def build_dashboard_message(
    *,
    vehicle_id: str,
    vss_path: str,
    payload: dict[str, Any],
    session_id: str,
) -> dict[str, Any]:
    """Build the document consumed by the SHIFT2SDV cloud ingestor."""
    vin = vehicle_id.strip()
    normalized_vss_path = vss_path.strip()
    normalized_session_id = session_id.strip()
    if not vin:
        raise ValueError("vehicle_id must not be empty")
    if not normalized_vss_path:
        raise ValueError("vss_path must not be empty")
    if not normalized_session_id:
        raise ValueError("session_id must not be empty")

    speed_kph = payload.get("speed_kph")
    if isinstance(speed_kph, bool) or not isinstance(speed_kph, (int, float)):
        raise ValueError("payload must include numeric speed_kph")
    if not math.isfinite(float(speed_kph)):
        raise ValueError("speed_kph must be finite")

    return {
        "vin": vin,
        "sessionId": normalized_session_id,
        "vss_path": normalized_vss_path,
        "data": {"value": float(speed_kph), "unit": "km/h"},
        "timestamp": _timestamp_to_unix_seconds(payload.get("timestamp")),
        "source": "shift-v2x-demo",
        "counter": payload.get("counter"),
    }
