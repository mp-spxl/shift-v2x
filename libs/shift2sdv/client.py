"""V2XClient – the main entry point for the shift2sdv SDK."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

import requests
import yaml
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

        # With YAML config for auto-initialized topics
        def on_message(topic: str, data: Any) -> None:
            print(f"Received on {topic}: {data}")
        
        with V2XClient(config_path="config.yaml", subscription_callback=on_message) as client:
            # Subscribers are auto-initialized from config
            pass

    Parameters
    ----------
    locator:
        Zenoh router endpoint, e.g. ``"tcp/edge-router:7447"``.
        Defaults to the ``ZENOH_CONNECT`` environment variable, or
        ``"tcp/localhost:7447"`` if unset. Ignored if zenoh_config_uri is provided.
    zenoh_config_uri:
        URI to Zenoh client configuration file, e.g. ``"file:///etc/zenoh/edge-client.json5"``.
        Defaults to the ``ZENOH_CONFIG_URI`` environment variable.
        When provided, takes precedence over locator.
    config_path:
        Path to YAML configuration file with subscriptions and publications lists.
        If provided, subscribers and publishers are auto-initialized on open().
    subscription_callback:
        Callback function for all auto-initialized subscribers (callback mode only).
        Called with (topic: str, data: Any) arguments for each message.
        Required when using config_path; ignored otherwise.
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
        zenoh_config_uri: Optional[str] = None,
        config_path: Optional[str] = None,
        subscription_callback: Optional[Callable[[str, Any], None]] = None,
        log_level: str = "info",
    ) -> None:
        self._zenoh_config_uri = zenoh_config_uri or os.environ.get("ZENOH_CONFIG_URI")
        self._config_path = config_path or os.environ.get("V2X_CONFIG", "config.yaml")
        self._log_level = log_level
        self._subscription_callback = subscription_callback
        self._config: dict[str, Any] = {}
        self._session: Optional[zenoh.Session] = None
        self._subscribers: dict[str, Subscriber] = {}
        self._publishers: dict[str, Publisher] = {}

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
        
        # Load and initialize from config if provided
        if self._config_path:
            self._load_config(self._config_path)
            self._initialize_from_config()
        
        return self

    def close(self) -> None:
        """Close the zenoh session and all auto-initialized subscribers/publishers."""
        # Close all subscribers and publishers
        for topic, subscriber in self._subscribers.items():
            try:
                subscriber.close()
            except Exception as e:
                logger.warning("error closing subscriber for '%s': %s", topic, e)
        self._subscribers.clear()
        
        for topic, publisher in self._publishers.items():
            try:
                publisher.close()
            except Exception as e:
                logger.warning("error closing publisher for '%s': %s", topic, e)
        self._publishers.clear()
        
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
    # Config loading and auto-initialization
    # ------------------------------------------------------------------

    def _load_config(self, config_path: str) -> None:
        """Load YAML configuration from file.
        
        Expected YAML structure::
        
            subscriptions:
              - demo/edge/telemetry
              - demo/edge/status
            
            publications:
              - demo/cloud/commands
              - demo/cloud/logs
        """
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        try:
            with open(path, "r") as f:
                self._config = yaml.safe_load(f) or {}
            logger.info("loaded config from %s", config_path)
        except Exception as e:
            raise ValueError(f"Failed to load YAML config: {e}") from e

    def _initialize_from_config(self) -> None:
        """Auto-initialize subscribers and publishers from loaded config.
        
        All auto-initialized subscribers operate in callback mode only.
        Iterator mode is not supported for config-based subscribers.
        """
        subscriptions = self._config.get("subscriptions", [])
        publications = self._config.get("publications", [])
        
        # Initialize subscribers in callback mode
        for topic in subscriptions:
            try:
                callback = self._make_subscriber_callback(topic)
                # Subscribers are always callback-driven when auto-initialized
                subscriber = self.subscriber(topic, on_sample=callback)
                self._subscribers[topic] = subscriber
                logger.info("auto-initialized subscriber for '%s'", topic)
            except Exception as e:
                logger.error("failed to initialize subscriber for '%s': %s", topic, e)
        
        # Initialize publishers
        for topic in publications:
            try:
                publisher = self.publisher(topic)
                self._publishers[topic] = publisher
                logger.info("auto-initialized publisher for '%s'", topic)
            except Exception as e:
                logger.error("failed to initialize publisher for '%s': %s", topic, e)

    def _make_subscriber_callback(self, topic: str) -> Callable[[Sample], None]:
        """Create a callback that wraps the subscription_callback handler with topic info."""
        def callback(sample: Sample) -> None:
            if self._subscription_callback is None:
                return
            try:
                # Extract payload and convert to string
                payload = sample.payload
                if isinstance(payload, dict):
                    # Payload is already a dict (some Zenoh versions)
                    data = payload
                elif isinstance(payload, str):
                    # Payload is already a string
                    try:
                        data = json.loads(payload)
                    except json.JSONDecodeError:
                        data = payload
                elif hasattr(payload, 'to_string'):
                    # Payload has to_string() method
                    payload_str = payload.to_string()
                    try:
                        data = json.loads(payload_str)
                    except json.JSONDecodeError:
                        data = payload_str
                else:
                    # Fallback: convert to string
                    payload_str = str(payload)
                    try:
                        data = json.loads(payload_str)
                    except json.JSONDecodeError:
                        data = payload_str
                
                self._subscription_callback(topic, data)
            except Exception as e:
                logger.error("error in subscription_callback for '%s': %s", topic, e)
        return callback

    def get_subscriber(self, topic: str) -> Optional[Subscriber]:
        """Get an auto-initialized subscriber by topic.
        
        Returns None if not initialized or not found in config.
        """
        return self._subscribers.get(topic)

    def get_publisher(self, topic: str) -> Optional[Publisher]:
        """Get an auto-initialized publisher by topic.
        
        Returns None if not initialized or not found in config.
        """
        return self._publishers.get(topic)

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
