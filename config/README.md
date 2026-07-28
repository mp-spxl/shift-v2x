# Router Configs

- `edge-router.json5`: edge-side router listening on `tcp/0.0.0.0:7447`, connected to cloud router at `tcp/cloud-router:7448`.
- `cloud-router.json5`: cloud-side router listening on `tcp/0.0.0.0:7448`.

These configs are mounted into router containers by Docker Compose.

## TLS/mTLS Setup

For mutual TLS authentication between cloud and edge routers, see [MTLS Setup Guide](tls/MTLS_SETUP.md).
