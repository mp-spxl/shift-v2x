# Quickstart

## Prerequisites

- Docker and Docker Compose
- Optional for docs preview: Python 3.10+

## Start The Stack

From repository root:

```bash
docker compose down --remove-orphans
docker compose up -d --build
```

## Validate Router Connectivity

```bash
docker compose logs edge-router --tail=100
docker compose logs cloud-router --tail=100
```

You should see each router listening on its configured TCP endpoint and a peer link established from edge to cloud.

## Validate End-to-End Data

```bash
docker compose logs edge-service --tail=20
docker compose logs cloud-service --tail=20
```

Expected behavior:

- `edge-service` prints `put` lines with incrementing counters.
- `cloud-service` prints `recv` lines containing the same JSON payloads.

## Stop The Stack

```bash
docker compose down
```
