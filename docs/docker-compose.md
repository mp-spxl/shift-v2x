# Docker Compose Deployment

This guide explains how to deploy SHIFT2SDV services using Docker Compose.

## Quick Start

From the repository root:

```bash
# Create Docker network
docker network create backbone || true

# Start all services
docker compose -f example/docker-compose.yml up --build

# View logs
docker compose -f example/docker-compose.yml logs -f

# Stop services
docker compose -f example/docker-compose.yml down
```

## Service Architecture

The `example/docker-compose.yml` file includes:

- **Edge Zenoh Router** — Routes edge service messages
- **Cloud Zenoh Router** — Routes cloud service messages
- **Edge Service** — Publishes telemetry, subscribes to commands
- **Cloud Service** — Subscribes to telemetry, publishes commands

## Configuration

### Environment Variables

Services use the following environment variables:

| Service | Variable | Value |
|---|---|---|
| Edge Service | `ZENOH_CONNECT` | `tcp/edge-router:7447` |
| Edge Service | `V2X_CONFIG` | `/app/edge-service/config.yaml` |
| Cloud Service | `ZENOH_CONNECT` | `tcp/cloud-router:7448` |
| Cloud Service | `V2X_CONFIG` | `/app/cloud-service/config.yaml` |

### YAML Configuration

Services load their topic configuration from mounted YAML files:

- [example/edge-service/config.yaml](../example/edge-service/config.yaml) — Edge service topics
- [example/cloud-service/config.yaml](../example/cloud-service/config.yaml) — Cloud service topics

Modify these files to change which topics services subscribe to or publish on.

## Docker Compose File Structure

```yaml
include:
  - ../docker/docker-compose.local.yml  # Includes base router definitions

services:
  edge-service:
    build: ...                           # Build from Dockerfile
    environment:                         # Service configuration
    volumes:                             # Mount config files
    networks:
      - backbone                        # Connect to backbone network

  cloud-service:
    # Similar structure
    ...

networks:
  backbone:
    external: true                      # Uses externally created network
```

## Managing Services

### View Logs

All services:
```bash
docker compose -f example/docker-compose.yml logs -f
```

Specific service:
```bash
docker compose -f example/docker-compose.yml logs -f edge-service
```

### Rebuild Services

```bash
docker compose -f example/docker-compose.yml up --build
```

### Restart Services

```bash
docker compose -f example/docker-compose.yml restart edge-service
```

### Remove Containers and Volumes

```bash
docker compose -f example/docker-compose.yml down -v
```

## Modifying Services

### Change Configuration

1. Edit the YAML config file
2. Restart the service:
   ```bash
   docker compose -f example/docker-compose.yml restart edge-service
   ```

### Change Code

1. Edit Python code in `example/`
2. Rebuild and restart:
   ```bash
   docker compose -f example/docker-compose.yml up --build
   ```

### Add New Service

1. Add service definition to `docker-compose.yml`
2. Create `Dockerfile` for the new service
3. Create configuration file
4. Rebuild and start:
   ```bash
   docker compose -f example/docker-compose.yml up --build
   ```

## Networking

### Backbone Network

All services connect via the `backbone` Docker network. This enables:

- Service-to-service communication using service names as hostnames
- `tcp/edge-router:7447` resolves inside the network
- Isolation from other Docker networks

### Create Network

```bash
docker network create backbone
```

### Verify Network

```bash
docker network ls
docker network inspect backbone
```

## Troubleshooting

### Services Can't Communicate

**Problem:** Services fail to connect to routers

**Solution:**
1. Verify network exists: `docker network ls | grep backbone`
2. Check service logs: `docker logs edge-service`
3. Verify routers are running: `docker ps | grep router`

### Config File Not Found

**Problem:** `FileNotFoundError: Config file not found`

**Solution:**
1. Check volume mounts: `docker inspect edge-service`
2. Verify config files exist: `ls example/edge-service/config.yaml`
3. Check file paths in docker-compose.yml

### Port Conflicts

**Problem:** Port already in use

**Solution:**
1. Find what's using the port: `lsof -i :7447`
2. Change port in `docker/docker-compose.local.yml`
3. Update `ZENOH_CONNECT` in services

## Production Considerations

### Image Registry

For production deployments, use a container registry:

```yaml
cloud-service:
  image: registry.example.com/shift/cloud-service:1.0
```

### Resource Limits

Add resource constraints:

```yaml
services:
  edge-service:
    ...
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

### Logging

Configure log drivers for centralized logging:

```yaml
services:
  edge-service:
    ...
    logging:
      driver: json-file
      options:
        max-size: '10m'
        max-file: '3'
```

### Health Checks

Add health checks to services:

```yaml
services:
  edge-service:
    ...
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

## See Also

- [Local Environment](local-environment.md) — Quick start guide
- [Kubernetes](kubernetes.md) — Production deployments
- [YAML Configuration](yaml-config.md) — Topic management
