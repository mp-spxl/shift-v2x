# SHIFT2SDV - V2X communication

A Python SDK for edge-to-cloud V2X communication built on [Eclipse Zenoh](https://zenoh.io).

## Features

- **YAML Configuration** — Declaratively define subscriptions and publications in YAML
- **Auto-initialization** — Automatically create and manage subscribers and publishers on client startup
- **Unified Callbacks** — Single callback interface for all subscribers with automatic payload parsing
- **Easy Publisher Access** — Simple API to get auto-initialized publishers by topic
- **Request-Reply Patterns** — Built-in queryable support for RPC-style communication
- **Docker Ready** — Full Docker Compose example with edge and cloud services

## Quick Start

### Python API with YAML Config

```python
from shift2sdv import V2XClient

def handle_telemetry(topic: str, data):
    print(f"Received on {topic}: {data}")

with V2XClient(config_path="config.yaml", subscription_callback=handle_telemetry) as client:
    # Subscribers auto-initialized from config
    
    # Get auto-initialized publisher
    pub = client.get_publisher(\"demo/cloud/commands\")
    if pub:
        pub.put({\"command\": \"start\"})
```

### YAML Configuration

```yaml
subscriptions:
  - demo/edge/telemetry
  - demo/edge/status

publications:
  - demo/cloud/commands
  - demo/cloud/logs
```

### Docker Example

```bash
docker network create backbone || true
docker compose -f example/docker-compose.yml up --build
```

The example starts edge and cloud services that communicate via Zenoh routers.

## Documentation

The documentation is available [here](docs/index.md).

- **[Quickstart](docs/quickstart.md)** — Get up and running in 5 minutes
- **[YAML Configuration Guide](docs/yaml-config.md)** — Configure topics declaratively
- **[SDK Reference](docs/sdk-reference.md)** — Complete API documentation
- **[Tutorial](docs/tutorial.md)** — Deeper examples and patterns



