# Architecture

This setup models two network zones connected through routers.

## Data Path

1. Edge publisher writes telemetry on `demo/edge/telemetry`.
2. `edge-router` receives the publication.
3. `edge-router` forwards to `cloud-router` using its configured upstream connect endpoint.
4. Cloud subscriber receives the sample by subscribing to `demo/edge/**`.

## Topology Diagram

```mermaid
flowchart LR
    ES[edge-service\nPython publisher]
    ER[edge-router\nzenohd :7447]
    CR[cloud-router\nzenohd :7448]
    CS[cloud-service\nPython subscriber]

    ES --> ER
    ER --> CR
    CR --> CS
```

## Network Design

- `edge-service` and `edge-router` share the `edge` Docker network.
- `cloud-service` and `cloud-router` share the `cloud` Docker network.
- Routers also share `backbone` so they can connect to each other.

This preserves the edge and cloud split while still enabling deterministic router peering.
