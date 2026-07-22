"""V2XClient – the main entry point for the shift2sdv SDK."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import requests
import zenoh

from ._session import build_config, open_session_with_retry
from .publisher import Publisher
from .queryable import Queryable, QueryHandler
from .subscriber import Sample, Subscriber

logger = logging.getLogger(__name__)


class V2XClient:
    """A high-level Zenoh client for the SHIFT edge-to-cloud stack.

    The client manages the underlying zenoh session and exposes factory methods
    for :class:`Publisher` and :class:`Subscriber` instances.

    Usage::

        with V2XClient(locator="tcp/edge-router:7447") as client:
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

    def is_connected(self) -> bool:
        """Return True if the Zenoh session is currently open."""
        return self._session is not None

    def open(self) -> "V2XClient":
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

    def queryable(
        self,
        key_expr: str,
        handler: QueryHandler,
    ) -> Queryable:
        """Declare and return a :class:`Queryable` for *key_expr*.

        *handler* is a callable that takes a key expression string and returns
        a response payload (str, bytes, dict, or list).
        """
        return Queryable(self._require_session(), key_expr, handler)

    def query_data(self, key_expr: str, timeout_sec: float = 5.0) -> Any:
        """Query data from a key expression via Zenoh query.

        Parameters
        ----------
        key_expr : str
            Key expression to query, e.g. "demo/cloud/firmware".
        timeout_sec : float
            Query timeout in seconds. Defaults to 5.0.

        Returns
        -------
        Any
            First response payload (parsed JSON if applicable, otherwise raw text).

        Raises
        ------
        RuntimeError
            If no responses are received within the timeout.
        """
        import time
        
        session = self._require_session()
        logger.debug("querying '%s' with timeout %.1fs", key_expr, timeout_sec)
        
        start_time = time.time()
        received_response = False
        
        try:
            # Get the receiver - session.get() blocks and collects replies
            receiver = session.get(key_expr)
            logger.debug("receiver created, listening for replies...")
            
            # Iterate through replies
            for reply in receiver:
                elapsed = time.time() - start_time
                if elapsed > timeout_sec:
                    logger.debug("timeout exceeded after %.2fs", elapsed)
                    break
                
                try:
                    logger.debug("processing reply: %s", type(reply).__name__)
                    # Try to get the sample - ok might be a property or method
                    if callable(reply.ok):
                        sample = reply.ok()
                    else:
                        sample = reply.ok
                    
                    logger.debug("extracted sample: %s", type(sample).__name__)
                    response_str = sample.payload.to_string()
                    logger.debug("query response on '%s': %s", key_expr, response_str)
                    received_response = True
                    
                    try:
                        return json.loads(response_str)
                    except json.JSONDecodeError:
                        return response_str
                except Exception as e:
                    logger.debug("skipping error reply: %s", e)
                    continue
        except Exception as e:
            logger.debug("query iteration error: %s", e)
            if not received_response:
                raise RuntimeError(
                    f"Failed to query '{key_expr}': {e}"
                )
        
        raise RuntimeError(
            f"No responses received for query '{key_expr}' within {timeout_sec}s"
        )

    # ------------------------------------------------------------------
    # Context-manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "V2XClient":
        return self.open()

    def __exit__(self, *_: object) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _require_session(self) -> zenoh.Session:
        if self._session is None:
            raise RuntimeError(
                "V2XClient is not connected. Call open() or use it as a context manager."
            )
        return self._session
