# SHIFT2SDV Zenoh: Edge to Cloud

This repository demonstrates an Eclipse Zenoh edge-cloud path:

- edge service (publisher)
- edge router
- cloud router
- cloud service (subscriber)

The baseline deployment uses plain TCP and Docker Compose so you can validate message flow quickly.

## What You Get

- A local topology with two Zenoh routers connected over a router backbone.
- A Python edge service that publishes telemetry periodically.
- A Python cloud service that subscribes to edge data and prints received samples.
- MkDocs documentation and a tutorial for client setup and verification.

## Quick Links

- [Architecture](getting-started/architecture.md)
- [Quickstart](getting-started/quickstart.md)
- [Tutorial: Edge Client to Cloud Service](tutorial/edge-to-cloud-client.md)
- [Troubleshooting](tutorial/troubleshooting.md)
