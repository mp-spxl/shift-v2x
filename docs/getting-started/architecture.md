# Architecture

This setup models two network zones connected through routers.

## Data Path

1. Edge client writes telemetry on `demo/edge/telemetry` using the `shift2sdv` SDK.
2. `edge-router` receives the publication.
3. `edge-router` forwards to `cloud-router` using its configured upstream connect endpoint.
4. Cloud client receives the sample by subscribing to `demo/edge/**`.

## Topology Diagram

```mermaid
flowchart LR
    SDK[shift2sdv SDK\nlibs/]
    EC[edge client\nPython publisher]
    ER[edge-router\nzenohd :7447]
    CR[cloud-router\nzenohd :7448]
    CC[cloud client\nPython subscriber]

    SDK --> EC
    SDK --> CC
    EC --> ER
    ER --> CR
    CR --> CC
```

## SDK Layer

Clients use the `shift2sdv` Python SDK (`libs/shift2sdv/`) instead of calling the raw
Zenoh API directly. The SDK provides:

| Class | Purpose |
|---|---|
| `V2XClient` | Manages the Zenoh session (config, connect-with-retry, lifecycle) |
| `Publisher` | Wraps `session.declare_publisher`; accepts `dict`, `str`, or `bytes` |
| `Subscriber` | Wraps `session.declare_subscriber`; iterator or callback mode |
| `Sample` | Decoded sample dataclass (auto-parses JSON payloads) |

Configuration is read from environment variables (`ZENOH_CONNECT`, `ZENOH_CONNECT_RETRIES`,
`ZENOH_CONNECT_RETRY_DELAY_SEC`) with sensible defaults, and can be overridden via constructor
arguments.

## Network Design

- The `edge-router` and `cloud-router` are managed by Docker Compose.
- Clients connect directly to routers over TCP (host ports `17447` for edge, `17448` for cloud).
- Routers share a `backbone` network so they can peer with each other.

This preserves the edge and cloud split while keeping client code free of container dependencies.

## HTTP API Access (Optional)

The Zenoh routers can optionally expose an HTTP API for introspection and debugging when built with the HTTP plugin enabled. The `V2XClient` SDK provides methods to interact with HTTP-enabled routers:

```python
# These methods work when a router has HTTP enabled:
info = client.info()  # Fetch router stats
client.http_put("key/expr", data)  # Publish via HTTP
data = client.http_get("key/expr")  # Query via HTTP
```

To enable HTTP support in your routers, build a custom Zenoh image that includes the [HTTP plugin](https://github.com/eclipse-zenoh/zenoh/tree/main/plugins/zenoh-plugin-http) and configure it in the router's JSON5 config file.
