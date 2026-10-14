"""COVESA VSS/VDM-aligned topic hierarchy: vehicles/<vehicle-id>/<v2x-type>/<service-type>/<sub-path>."""

from __future__ import annotations

import re

V2X_TYPES = frozenset({"v2cloud", "v2i", "v2v", "v2p"})
SERVICE_TYPES = frozenset({"telemetry", "command", "alert", "query", "event"})

# VSS path: rooted at "Vehicle", PascalCase segments (e.g. Vehicle/Chassis/SteeringWheel/Angle).
VSS_PATH_RE = re.compile(r"^Vehicle(/[A-Z][A-Za-z0-9]*)*$")


def validate_v2x_type(v2x_type: str) -> str:
    """Return *v2x_type* if it is one of :data:`V2X_TYPES`, else raise ``ValueError``."""
    if v2x_type not in V2X_TYPES:
        raise ValueError(
            f"invalid v2x_type {v2x_type!r}; must be one of {sorted(V2X_TYPES)}"
        )
    return v2x_type


def validate_service_type(service_type: str) -> str:
    """Return *service_type* if it is one of :data:`SERVICE_TYPES`, else raise ``ValueError``."""
    if service_type not in SERVICE_TYPES:
        raise ValueError(
            f"invalid service_type {service_type!r}; must be one of {sorted(SERVICE_TYPES)}"
        )
    return service_type


def validate_vss_path(path: str) -> str:
    """Return *path* if it matches the VSS naming convention, else raise ``ValueError``."""
    if not VSS_PATH_RE.match(path):
        raise ValueError(
            f"invalid VSS sub-path {path!r}; must start with 'Vehicle' and use "
            "PascalCase, '/'-separated segments, e.g. 'Vehicle/Chassis/SteeringWheel/Angle'"
        )
    return path


def build_topic(vehicle_id: str, v2x_type: str, service_type: str, sub_path: str) -> str:
    """Build a validated ``vehicles/<vehicle-id>/<v2x-type>/<service-type>/<sub-path>`` key expression."""
    validate_v2x_type(v2x_type)
    validate_service_type(service_type)
    validate_vss_path(sub_path)
    return f"vehicles/{vehicle_id}/{v2x_type}/{service_type}/{sub_path}"
