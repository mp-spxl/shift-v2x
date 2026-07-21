"""ShiftClient – the main entry point for the shift2sdv SDK."""

from __future__ import annotations

import logging
import os
from typing import Callable, Optional

import zenoh

from ._session import build_config, open_session_with_retry
from .publisher import Publisher
from .subscriber import Sample, Subscriber

logger = logging.getLogger(__name__)


class ShiftClient:
    """A high-level Zenoh client for the SHIFT edge-to-cloud stack.

    The client manages the underlying zenoh session and exposes factory methods
    for :class:`Publisher` and :class:`Subscriber` instances.

    Usage::

        with ShiftClient(locator="tcp/edge-router:7447") as client:
            with client.publisher("demo/edge/telemetry") as pub:
                pub.put({"temperature_c": 21.5})

    Parameters
    ----------
    locator:
        Zenoh router endpoint, e.g. ``"tcp/edge-router:7447"``.
        Defaults to the ``ZENOH_CONNECT`` environment variable, or
        ``"tcp/localhost:7447"`` if unset.
    connect_retries:
        Number of connection attempts before raising.  Defaults to
        ``ZENOH_CONNECT_RETRIES`` env var or ``30``.
    connect_retry_delay:
        Seconds between connection attempts.  Defaults to
        ``ZENOH_CONNECT_RETRY_DELAY_SEC`` env var or ``1.0``.
    log_level:
        Zenoh internal log level (passed to :func:`zenoh.init_log_from_env_or`).
    """

    def __init__(
        self,
        locator: Optional[str] = None,
        connect_retries: Optional[int] = None,
        connect_retry_delay: Optional[float] = None,
        log_level: str = "info",
    ) -> None:
        self._locator = locator or os.environ.get("ZENOH_CONNECT", "tcp/localhost:7447")
        self._retries = connect_retries if connect_retries is not None else int(
            os.environ.get("ZENOH_CONNECT_RETRIES", "30")
        )
        self._delay = connect_retry_delay if connect_retry_delay is not None else float(
            os.environ.get("ZENOH_CONNECT_RETRY_DELAY_SEC", "1.0")
        )
        self._log_level = log_level
        self._session: Optional[zenoh.Session] = None

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    def open(self) -> "ShiftClient":
        """Open the zenoh session.  Called automatically when used as a context manager."""
        zenoh.init_log_from_env_or(self._log_level)
        config = build_config(self._locator)
        logger.info("connecting to %s", self._locator)
        self._session = open_session_with_retry(config, self._retries, self._delay)
        logger.info("session open")
        return self

    def close(self) -> None:
        """Close the zenoh session."""
        if self._session is not None:
            self._session.close()
            self._session = None
            logger.info("session closed")

    # ------------------------------------------------------------------
    # Factory methods
    # ------------------------------------------------------------------

    def publisher(self, key_expr: str) -> Publisher:
        """Declare and return a :class:`Publisher` for *key_expr*."""
        return Publisher(self._require_session(), key_expr)

    def subscriber(
        self,
        key_expr: str,
        on_sample: Optional[Callable[[Sample], None]] = None,
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for *key_expr*.

        Pass *on_sample* for callback-driven reception, or omit it to use the
        subscriber as an iterator.
        """
        return Subscriber(self._require_session(), key_expr, on_sample)

    # ------------------------------------------------------------------
    # Context-manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "ShiftClient":
        return self.open()

    def __exit__(self, *_: object) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _require_session(self) -> zenoh.Session:
        if self._session is None:
            raise RuntimeError(
                "ShiftClient is not connected. Call open() or use it as a context manager."
            )
        return self._session
