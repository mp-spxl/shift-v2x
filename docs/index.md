# SHIFT2SDV - V2X Communication

This repository demonstrates an Eclipse Zenoh edge-cloud path:

- edge client (publisher) — run locally with the `shift2sdv` SDK
- edge router
- cloud router
- cloud client (subscriber) — run locally with the `shift2sdv` SDK

The baseline deployment uses plain TCP and Docker Compose so you can validate message flow quickly.

## What You Get

- A local topology with two Zenoh routers managed by Docker Compose.
- A reusable Python SDK (`shift2sdv`) in `libs/` that wraps the raw Zenoh client behind a clean, high-level interface.
- Example service implementations in `example/` that use the SDK.

## Repository Layout

```
config/          Zenoh router configuration files
docs/            This documentation
libs/
  shift2sdv/     Python SDK (V2XClient, Publisher, Subscriber)
services/
  edge-service/  Example telemetry publisher (uses shift2sdv)
  cloud-service/ Example telemetry subscriber (uses shift2sdv)
```

## Quick Links

- [Architecture](getting-started/architecture.md)
- [Quickstart](getting-started/quickstart.md)
- [Tutorial: Edge Client to Cloud Service](tutorial/edge-to-cloud-client.md)
- [Troubleshooting](tutorial/troubleshooting.md)
- [TODOs](tutorial/TODOs.md)

## How to build this documentation
To build the documentation, clone the repository and run:

```bash
make documentation
```

Then open the url [http://127.0.0.1:8000](http://127.0.0.1:8000) in a browser.