# SHIFT2SDV - V2X Communication

## Introduction

This repository provides an SDK for edge-to-cloud V2X (vehicle-to-everything) communication built on [Eclipse Zenoh](https://zenoh.io). It provides a high-level, declarative interface for managing distributed publish-subscribe messaging between edge services (deployed in-vehicle) and cloud services (deployed off-vehicle). This documentation includes a [quickstart example](quickstart.md) with a working edge-cloud architecture and an in-depth [tutorial](tutorial.md) with real-world patterns.

### Key Features

- **YAML Configuration** — Define subscriptions and publications in a declarative YAML file
- **Auto-initialization** — Automatically create and manage subscribers and publishers on client startup
- **Unified Callbacks** — Single callback interface for all subscribers with automatic payload parsing
- **Request-Reply Patterns** — Built-in queryable support for RPC-style communication
- **Zenoh-Based** — Leverages Eclipse Zenoh's efficient pub-sub protocol with routing capabilities
- **Docker Ready** — Complete Docker Compose example with edge and cloud services


## Quick Links

<!-- - [Architecture](getting-started/architecture.md) -->
- [Quickstart](quickstart.md)
- [Tutorial](tutorial.md)
- [Troubleshooting](troubleshooting.md)


## How to build this documentation
To build the documentation, clone the repository and run:

```bash
make documentation
```

Then open the url [http://127.0.0.1:8000](http://127.0.0.1:8000) in a browser.


## TODO

- Define topic and message structure according to COVESA
- Local cache and retransmission to handle communication interruptions
- V2V/V2I comunication middleware integration
- Credential wallet for storing secrets, certificates, etc.
- ACLs management