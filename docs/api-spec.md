# API Specification

Machine-readable specifications for the two communication patterns exposed by the
`shift2sdv` SDK's per-service-type convenience methods (see [SDK Reference](sdk-reference.md)).

## AsyncAPI — pub/sub channels

Describes the `telemetry`, `command`, `alert`, and `event` service-types
(`publish_<type>()` / `subscribe_<type>()`), each addressed as
`vehicles/{vehicleId}/{v2xType}/<service-type>/{vssPath}`.

- [Open the AsyncAPI viewer](api/asyncapi.html){target=_blank}
- [Raw spec (asyncapi.yaml)](api/asyncapi.yaml){target=_blank}

## OpenAPI — query surface

Describes the `query` service-type (`query()` / `serve_query()`), modeled as an
HTTP `GET` operation for visualization purposes only — no HTTP server is deployed
by this repository; the actual transport is a Zenoh get/queryable exchange.

- [Open the OpenAPI viewer](api/openapi.html){target=_blank}
- [Raw spec (openapi.yaml)](api/openapi.yaml){target=_blank}
