"""Publisher wrapper."""

from __future__ import annotations

import json
import logging
from typing import Any

import zenoh

logger = logging.getLogger(__name__)


class Publisher:
    """A thin wrapper around a zenoh publisher.

    Instances are created by :meth:`ShiftClient.publisher` and should be used
    as a context manager::

        with client.publisher("demo/edge/telemetry") as pub:
            pub.put({"temperature_c": 21.5})
    """

    def __init__(self, session: zenoh.Session, key_expr: str) -> None:
        self._key_expr = key_expr
        self._publisher: zenoh.Publisher = session.declare_publisher(key_expr)
        logger.debug("publisher declared on '%s'", key_expr)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def put(self, payload: Any) -> None:
        """Publish *payload* on the declared key expression.

        *payload* may be a :class:`str`, :class:`bytes`, or any JSON-serialisable
        object (dict, list, …).  Dicts and lists are automatically serialised to JSON.
        """
        if isinstance(payload, (dict, list)):
            raw = json.dumps(payload)
        elif isinstance(payload, bytes):
            raw = payload.decode()
        else:
            raw = str(payload)

        self._publisher.put(raw)
        logger.debug("put on '%s': %s", self._key_expr, raw)

    def close(self) -> None:
        """Un-declare the publisher and release resources."""
        self._publisher.undeclare()
        logger.debug("publisher on '%s' closed", self._key_expr)

    # ------------------------------------------------------------------
    # Context-manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "Publisher":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
