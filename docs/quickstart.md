# Quickstart
The following steps will launch a local setup with two Zenoh routers  that allows the communication between two services ideally deployed on edge (in-vehicle) and on cloud (off-vehicle).

The example will start, locally, four docker containers:
- an edge and a cloud Zenoh routers
- an edge service that publishes data to a Zenoh topic
- a cloud service that subscribes and listen for data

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
Inspect the containers logs with, for example:
```
docker compose f example/docker-compose.yml logs cloud-service -f
```

## Stop the containers

```bash
docker compose -f example/docker-compose.yml down
```
