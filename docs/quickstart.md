# Quickstart

The following steps will launch a local setup with two Zenoh routers that allows communication between two services, ideally deployed on edge (in-vehicle) and on cloud (off-vehicle).

The example will start four Docker containers:

- Edge and cloud Zenoh routers
- An edge service that publishes telemetry
- A cloud service that subscribes to telemetry events

```mermaid
flowchart LR
    A["edge service"] --> B["edge router"] --> C["cloud router"] --> D["cloud service"]
```

## Prerequisites

A minimal setup requires [Docker and Docker Compose](https://docs.docker.com/engine/install).

## Run the example

To launch the example, from the repository root, run:

```bash
docker network create backbone || true
docker compose -f example/docker-compose.yml up --build
```

Inspect container logs:
```bash
docker compose -f example/docker-compose.yml logs cloud-service -f
docker compose -f example/docker-compose.yml logs edge-service -f
```

You should see:

- Edge service publishing telemetry every 1 second
- Cloud service receiving telemetry via the unified `subscription_callback` (callback mode only)
- Firmware query response from cloud service


## Stop the containers

```bash
docker compose -f example/docker-compose.yml down
```

## Next Steps

- See [SDK Reference](sdk-reference.md) for the complete API
- See [Tutorial](tutorial.md) for step by step implementation
