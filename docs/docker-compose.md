# Docker Compose — Local Example

The repository includes a Docker Compose setup that runs a complete edge-to-cloud stack locally.

## Services

The local example (`example/docker-compose.yml`) starts four containers:

| Container | Image | Port | Role |
|---|---|---|---|
| `edge-router` | `eclipse/zenoh:latest` | `17447` → `7447` | Edge Zenoh router |
| `cloud-router` | `eclipse/zenoh:latest` | `17448` → `7448` | Cloud Zenoh router |
| `edge-service` | Built locally | — | Publishes telemetry, subscribes to commands |
| `cloud-service` | Built locally | — | Subscribes to telemetry, publishes commands |

## Configuration Files

Each service loads its configuration from a mounted YAML file:

- `example/edge-service/config.yaml` — Edge service subscriptions and publications
- `example/cloud-service/config.yaml` — Cloud service subscriptions and publications
- `config/edge-router.local.json5` — Edge router configuration
- `config/cloud-router.local.json5` — Cloud router configuration

## Start the Stack

```bash
# Create the shared Docker network (first time only)
docker network create backbone

# Build images and start all services
docker compose -f example/docker-compose.yml up --build
```

## View Logs

All services:
```bash
docker compose -f example/docker-compose.yml logs -f
```

Single service:
```bash
docker compose -f example/docker-compose.yml logs -f edge-service
docker compose -f example/docker-compose.yml logs -f cloud-service
```

## Stop the Stack

```bash
docker compose -f example/docker-compose.yml down
```

## Modifying Topics

Edit the service YAML config files to change subscriptions and publications, then restart:

```bash
# Edit topics
vim example/edge-service/config.yaml

# Restart service to reload config
docker compose -f example/docker-compose.yml restart edge-service
```

## Rebuilding After Code Changes

```bash
docker compose -f example/docker-compose.yml up --build
```
