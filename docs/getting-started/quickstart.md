# Quickstart

## Prerequisites

- Docker and Docker Compose
- Python 3.10+ with the `shift2sdv` SDK installed (`pip install -e libs/`)

## Start The Routers

From repository root:

```bash
docker compose up -d
```

This starts `edge-router` (port `17447`) and `cloud-router` (port `17448`).

## Validate Router Connectivity

```bash
docker compose logs edge-router --tail=100
docker compose logs cloud-router --tail=100
```

You should see each router listening on its configured TCP endpoint and a peer link established from edge to cloud.

## Validate End-to-End Data

Open two terminals. In the first, start a subscriber against the cloud router:

```bash
python -c "
from shift2sdv import ShiftClient
with ShiftClient(locator='tcp/localhost:17448') as client:
    with client.subscriber('demo/edge/**') as sub:
        for sample in sub:
            print(sample.key_expr, sample.payload)
"
```

In the second, publish from the edge:

```bash
python -c "
from shift2sdv import ShiftClient
with ShiftClient(locator='tcp/localhost:17447') as client:
    with client.publisher('demo/edge/telemetry') as pub:
        pub.put({'source': 'quickstart', 'value': 42})
print('sent')
"
```

The subscriber terminal should print the received payload.

## Stop The Routers

```bash
docker compose down
```
