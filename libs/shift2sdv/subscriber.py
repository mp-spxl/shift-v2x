"""Subscriber wrapper."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Optional

import zenoh

logger = logging.getLogger(__name__)


@dataclass
class Sample:
    """A received zenoh sample with decoded payload."""

    key_expr: str
    payload: Any
    """Decoded payload: a dict/list if the message was JSON, otherwise a :class:`str`."""
    raw: str = field(repr=False)
    kind: Any = field(repr=False)

    @classmethod
    def _from_zenoh(cls, sample: zenoh.Sample) -> "Sample":
        raw = sample.payload.to_string()
        try:
            payload = json.loads(raw)
        except (json.JSONDecodeError, ValueError):
            payload = raw
        return cls(
            key_expr=str(sample.key_expr),
            payload=payload,
            raw=raw,
            kind=sample.kind,
        )


class Subscriber:
    """A thin wrapper around a zenoh subscriber.

    Instances are created by :meth:`ShiftClient.subscriber` and should be used
    as a context manager.

    **Callback mode** – supply *on_sample* to handle messages asynchronously::

        def handle(sample: Sample) -> None:
            print(sample.payload)

        with client.subscriber("demo/edge/**", on_sample=handle) as sub:
            stop_event.wait()

    **Iterator mode** – omit *on_sample* and iterate directly::

        with client.subscriber("demo/edge/**") as sub:
            for sample in sub:
                print(sample.payload)
    """

    def __init__(
        self,
        session: zenoh.Session,
        key_expr: str,
        on_sample: Optional[Callable[[Sample], None]] = None,
    ) -> None:
        self._key_expr = key_expr
        self._on_sample = on_sample
        self._closed = False

        if on_sample is not None:
            def _callback(raw_sample: zenoh.Sample) -> None:
                sample = Sample._from_zenoh(raw_sample)
                logger.debug("recv on '%s': %s", sample.key_expr, sample.raw)
                on_sample(sample)

            self._subscriber: zenoh.Subscriber = session.declare_subscriber(
                key_expr, _callback
            )
        else:
            self._subscriber = session.declare_subscriber(key_expr)

        logger.debug("subscriber declared on '%s'", key_expr)

    # ------------------------------------------------------------------
    # Iterator support (no-callback mode only)
    # ------------------------------------------------------------------

    def __iter__(self) -> Iterator[Sample]:
        if self._on_sample is not None:
            raise RuntimeError(
                "Cannot iterate a Subscriber created with on_sample; "
                "the callback handles incoming messages instead."
            )
        for raw_sample in self._subscriber:
            if self._closed:
                break
            sample = Sample._from_zenoh(raw_sample)
            logger.debug("recv on '%s': %s", sample.key_expr, sample.raw)
            yield sample

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Un-declare the subscriber and release resources."""
        self._closed = True
        self._subscriber.undeclare()
        logger.debug("subscriber on '%s' closed", self._key_expr)

    # ------------------------------------------------------------------
    # Context-manager support
    # ------------------------------------------------------------------

    def __enter__(self) -> "Subscriber":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
