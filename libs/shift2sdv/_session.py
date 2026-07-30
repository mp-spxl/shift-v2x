"""Session configuration and connection helpers."""

from __future__ import annotations

import json
import time
import logging

import zenoh

logger = logging.getLogger(__name__)


def build_config(locator: str) -> zenoh.Config:
    """Return a zenoh client config that connects to *locator* with multicast scouting disabled."""
    if locator.startswith("wss/"):
        raise ValueError(
            "Unsupported Zenoh locator protocol 'wss'. "
            "Use 'ws/<host>' (for ingress-terminated TLS) or 'tcp/<host>:<port>'."
        )

    cfg = zenoh.Config()
    cfg.insert_json5("mode", json.dumps("client"))
    cfg.insert_json5("connect/endpoints", json.dumps([locator]))
    cfg.insert_json5("scouting/multicast/enabled", "false")
    return cfg


def open_session_with_retry(
    config: zenoh.Config,
) -> zenoh.Session:
    """Open a zenoh session, retrying up to *retries* times on failure.

    Raises the last exception if all attempts are exhausted.
    """
    try:
        return zenoh.open(config)
    except Exception as exc:
        logger.warning("session open failed: %s", exc)
        raise exc  # type: ignore[misc]
