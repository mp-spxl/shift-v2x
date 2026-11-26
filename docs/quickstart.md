# Quickstart

The following steps will launch a local setup with two Zenoh routers that allows communication between two services, ideally deployed on edge (in-vehicle) and on cloud (off-vehicle).

The example will start four Docker containers:

- Edge and cloud Zenoh routers
- An edge service that publishes telemetry
- A cloud service that subscribes to telemetry events

```mermaid
flowchart LR
    A["edge app"] --> B["edge router"] --> C["cloud router"] --> D["cloud app"]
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
- Cloud service receiving telemetry via the subscriber callback
- Firmware query response from cloud service

## Send V2X telemetry to the SHIFT2SDV dashboard

In the SHIFT2SDV monorepo layout, the optional Compose overlay makes the edge
example publish the same speed sample both on its V2X topic and, in normalized
form, on the SHIFT2SDV cloud-ingestor topic. The existing cloud ingestor and
dashboard pipeline then handle persistence and visualization.

First configure and start the SHIFT2SDV cloud stack as described in the
SHIFT2SDV ACL runbook. The local credentials and TLS files must exist, and the
cloud router must be listening on port `7447`. From the workspace root:

```bash
docker compose --env-file SHIFT2SDV/config/shift2sdv.local.env -f SHIFT2SDV/services/docker-compose.cloud.yml up -d
docker network create backbone
docker compose -f example/docker-compose.yml -f example/docker-compose.shift2sdv.yml up --build
```

If the `backbone` network already exists, skip its creation. The overlay mounts
the local SHIFT2SDV credentials and TLS files read-only and uses the existing
`store_forward` identity to publish to `shift2sdv/vss/updates`. This role is
already allowed by the local cloud ACL. This demo overlay connects directly to
the cloud router and does not exercise the separate SHIFT2SDV edge
store-forward hop; use a dedicated least-privilege role instead of this
development identity outside the local demo.

Open `http://localhost:5173`, select VIN `VIN123456789`, then choose the session
whose ID is the UTC startup timestamp of the example container and the VSS signal
`Vehicle/Powertrain/CombustionEngine/Speed`. The demo payload uses numeric
`speed_kph` values and converts its ISO-8601 timestamp to Unix seconds before
publishing the SHIFT2SDV document. Restarting the example creates a new session.

Stop only the V2X example with:

```bash
docker compose -f example/docker-compose.yml -f example/docker-compose.shift2sdv.yml down
```

The SHIFT2SDV cloud and edge stacks can remain running.

## Stop the containers

```bash
docker compose -f example/docker-compose.yml down
```

## Next Steps

- See [SDK Reference](sdk-reference.md) for the complete API
- See [Tutorial](tutorial.md) for step by step implementation
