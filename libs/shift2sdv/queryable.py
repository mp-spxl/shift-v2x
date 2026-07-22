"""Queryable wrapper for request-response patterns."""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Optional

import zenoh

logger = logging.getLogger(__name__)


QueryHandler = Callable[[str], Any]
"""Type alias for a queryable handler: takes key_expr and returns a response payload."""


class Queryable:
    """A wrapper around a zenoh queryable for request-response patterns.

    Instances are created by :meth:`V2XClient.queryable` and should be used
    as a context manager::

        def firmware_handler(key_expr: str) -> dict:
            return {"version": "1.0.0", "url": "http://..."}

        with client.queryable("demo/cloud/firmware", firmware_handler) as qbl:
            # Queryable is now active and handling incoming queries
            pass
    """

    def __init__(
        self,
        session: zenoh.Session,
        key_expr: str,
        handler: QueryHandler,
    ) -> None:
        self._key_expr = key_expr
        self._handler = handler
        self._queryable: zenoh.Queryable = session.declare_queryable(
            key_expr, self._on_query
        )
        logger.debug("queryable declared on '%s'", key_expr)

    def _on_query(self, query: zenoh.Query) -> None:
        """Internal callback for incoming queries."""
        try:
            logger.debug("query received on '%s'", query.key_expr)
            response = self._handler(str(query.key_expr))

            # Serialize response
            if isinstance(response, (dict, list)):
                payload = json.dumps(response)
            elif isinstance(response, bytes):
                payload = response.decode()
            else:
                payload = str(response)

            query.reply(query.key_expr, payload)
            logger.debug("query replied on '%s': %s", query.key_expr, payload)
        except Exception as e:
            logger.error("error handling query on '%s': %s", query.key_expr, e)
            # Send error as response
            error_response = json.dumps({"error": str(e)})
            query.reply(query.key_expr, error_response)

    def close(self) -> None:
        """Undeclare the queryable and release resources."""
        self._queryable.undeclare()
        logger.debug("queryable undeclared on '%s'", self._key_expr)

    def __enter__(self) -> "Queryable":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
