"""V2XClient – the main entry point for the shift2sdv SDK."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import zenoh

from ._session import open_session_with_retry
from .publisher import Publisher
from .queryable import Queryable, QueryHandler
from .subscriber import Sample, Subscriber
from .topics import V2X_TYPES, build_topic, validate_v2x_type

logger = logging.getLogger(__name__)


class V2XClient:
    """A high-level Zenoh client for the SHIFT edge-to-cloud stack.

    The client manages the underlying zenoh session and exposes factory methods
    for :class:`Publisher` and :class:`Subscriber` instances.

    Usage::

        with V2XClient() as client:
            with client.publisher("demo/edge/telemetry") as pub:
                pub.put({"temperature_c": 21.5})

            def handle(sample: Sample) -> None:
                print(sample.payload)

            with client.subscriber("demo/edge/**", on_sample=handle) as sub:
                stop_event.wait()

    Parameters
    ----------
    zenoh_config_uri:
        URI to Zenoh client configuration file, e.g. ``"file:///etc/zenoh/edge-client.json5"``.
        Defaults to the ``ZENOH_CONFIG_URI`` environment variable.
    v2x_type:
        V2X communication type, one of ``"v2cloud"``, ``"v2i"``, ``"v2v"``, ``"v2p"``.
        Defaults to ``V2X_TYPE`` env var.
    vehicle_id:
        Vehicle identifier. Defaults to ``VEHICLE_ID`` env var.
    log_level:
        Zenoh internal log level (passed to :func:`zenoh.init_log_from_env_or`).

    Raises
    ------
    ValueError
        If *v2x_type* is not one of the supported V2X communication types.
    """

    def __init__(
        self,
        zenoh_config_uri: Optional[str] = None,
        v2x_type: Optional[str] = None,
        vehicle_id: Optional[str] = None,
        log_level: str = "info",
    ) -> None:
        self._zenoh_config_uri = zenoh_config_uri or os.environ.get("ZENOH_CONFIG_URI")
        resolved_v2x_type = v2x_type or os.environ.get("V2X_TYPE")
        if resolved_v2x_type is None:
            raise ValueError(
                f"invalid v2x_type {resolved_v2x_type!r}; must be one of {sorted(V2X_TYPES)}"
            )
        self._v2x_type = validate_v2x_type(resolved_v2x_type)
        self._vehicle_id = vehicle_id or os.environ.get("VEHICLE_ID", "")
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
        
        # Use ZENOH_CONFIG_URI if provided, otherwise build config from locator
        if self._zenoh_config_uri:
            logger.info("loading Zenoh config from %s", self._zenoh_config_uri)
            # Extract file path from URI (e.g., "file:///path/to/file.json5" -> "/path/to/file.json5")
            parsed = urlparse(self._zenoh_config_uri)
            if parsed.scheme == "file":
                config_path = parsed.path
                config = zenoh.Config.from_file(config_path)
                logger.info("loaded Zenoh config from file: %s", config_path)
            else:
                # For other schemes, try to load directly
                config = zenoh.Config.from_file(self._zenoh_config_uri)
                logger.info("loaded Zenoh config from: %s", self._zenoh_config_uri)
        else:
            raise ValueError("ZENOH_CONFIG_URI not provided; please set it or provide a locator")
        
        self._session = open_session_with_retry(config)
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
        return Publisher(self._require_session(), self._full_key(key_expr))

    def subscriber(
        self,
        key_expr: str,
        on_sample: Optional[Callable[[Sample], None]] = None,
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for *key_expr*.

        Pass *on_sample* for callback-driven reception, or omit it to use the
        subscriber as an iterator.
        """
        return Subscriber(self._require_session(), self._full_key(key_expr), on_sample)

    def queryable(
        self,
        key_expr: str,
        handler: QueryHandler,
    ) -> Queryable:
        """Declare and return a :class:`Queryable` for *key_expr*.

        *handler* is a callable that takes a key expression string and returns
        a response payload (str, bytes, dict, or list).
        """
        return Queryable(self._require_session(), self._full_key(key_expr), handler)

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
        key_expr = self._full_key(key_expr)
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
    # Per-service-type convenience methods
    #
    # These build COVESA VSS/VDM-aligned topics of the form
    # vehicles/<vehicle_id>/<v2x_type>/<service_type>/<sub_path>, where
    # sub_path is a VSS path (e.g. "Vehicle/Chassis/SteeringWheel/Angle").
    # ------------------------------------------------------------------

    def publish_telemetry(self, vss_path: str) -> Publisher:
        """Declare and return a :class:`Publisher` for the "telemetry" service-type."""
        return self._publish("telemetry", vss_path)

    def subscribe_telemetry(
        self, vss_path: str, on_sample: Optional[Callable[[Sample], None]] = None
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for the "telemetry" service-type."""
        return self._subscribe("telemetry", vss_path, on_sample)

    def publish_command(self, vss_path: str) -> Publisher:
        """Declare and return a :class:`Publisher` for the "command" service-type."""
        return self._publish("command", vss_path)

    def subscribe_command(
        self, vss_path: str, on_sample: Optional[Callable[[Sample], None]] = None
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for the "command" service-type."""
        return self._subscribe("command", vss_path, on_sample)

    def publish_alert(self, vss_path: str) -> Publisher:
        """Declare and return a :class:`Publisher` for the "alert" service-type."""
        return self._publish("alert", vss_path)

    def subscribe_alert(
        self, vss_path: str, on_sample: Optional[Callable[[Sample], None]] = None
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for the "alert" service-type."""
        return self._subscribe("alert", vss_path, on_sample)

    def publish_event(self, vss_path: str) -> Publisher:
        """Declare and return a :class:`Publisher` for the "event" service-type."""
        return self._publish("event", vss_path)

    def subscribe_event(
        self, vss_path: str, on_sample: Optional[Callable[[Sample], None]] = None
    ) -> Subscriber:
        """Declare and return a :class:`Subscriber` for the "event" service-type."""
        return self._subscribe("event", vss_path, on_sample)

    def query(self, vss_path: str, timeout_sec: float = 5.0) -> Any:
        """Request-side of the "query" service-type; wraps :meth:`query_data`."""
        return self.query_data(
            build_topic(self._vehicle_id, self._v2x_type, "query", vss_path),
            timeout_sec=timeout_sec,
        )

    def serve_query(self, vss_path: str, handler: QueryHandler) -> Queryable:
        """Reply-side of the "query" service-type; wraps :meth:`queryable`."""
        topic = build_topic(self._vehicle_id, self._v2x_type, "query", vss_path)
        return Queryable(self._require_session(), topic, handler)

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

    def _publish(self, service_type: str, vss_path: str) -> Publisher:
        topic = build_topic(self._vehicle_id, self._v2x_type, service_type, vss_path)
        return Publisher(self._require_session(), topic)

    def _subscribe(
        self,
        service_type: str,
        vss_path: str,
        on_sample: Optional[Callable[[Sample], None]] = None,
    ) -> Subscriber:
        topic = build_topic(self._vehicle_id, self._v2x_type, service_type, vss_path)
        return Subscriber(self._require_session(), topic, on_sample)

    def _full_key(self, key_expr: str) -> str:
        """Prepend vehicles/<vehicle_id>/<v2x_type>/ to key_expr."""
        return f"vehicles/{self._vehicle_id}/{self._v2x_type}/{key_expr}"

    def _require_session(self) -> zenoh.Session:
        if self._session is None:
            raise RuntimeError(
                "V2XClient is not connected. Call open() or use it as a context manager."
            )
        return self._session
