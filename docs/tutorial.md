# Tutorial: Setup A Zenoh Edge Client And Receive On Cloud

This tutorial walks through creating a Zenoh publisher client in edge and observing the payload at cloud.

```mermaid
flowchart LR
    A["edge service"] --> B["edge router"] --> C["cloud router"] --> D["cloud service"]
```

## Prerequisites

- Docker and Docker Compose
- Python 3.10+ with the `shift2sdv` SDK installed (`pip install -e libs/`)


## 1. Bring Up The Routers

```bash
docker compose up -d
```

This starts `edge-router` on port `17447` and `cloud-router` on port `17448`.

Verify both are running:

```bash
docker compose logs edge-router --tail=20
docker compose logs cloud-router --tail=20
```

Leave the routers running for the rest of the tutorial.

## 2. Build A Minimal Edge Client

Install the `shift2sdv` SDK from the `libs/` directory:

```bash
python -m pip install -e libs/
```

Initialize the client in your code, for example:

```python
import time
from shift2sdv import V2XClient

keyexpr = "demo/edge/telemetry"

with V2XClient(locator="tcp/localhost:17447") as client:
    with client.publisher(keyexpr) as pub:
        for i in range(10):
            payload = {"source": "edge-client", "counter": i}
            pub.put(payload)
            print(f"sent: {payload}")
            time.sleep(1)
```

## 3. Confirm Delivery In Cloud

In a second terminal, start a local subscriber connected to the cloud router:

```python
from shift2sdv import V2XClient

with V2XClient(locator="tcp/localhost:17448") as client:
    with client.subscriber("demo/edge/**") as sub:
        for sample in sub:
            print(f"[cloud] key={sample.key_expr} payload={sample.payload}")
```

You should see entries similar to:

```text
[cloud] key=demo/edge/telemetry payload={'source': 'edge-client', 'counter': 0}
```

This verifies the full edge client -> edge-router -> cloud-router -> cloud client path.

## 4. Cleanup

```bash
docker compose down
```
