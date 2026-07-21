# Tutorial: Setup A Zenoh Edge Client And Receive On Cloud

This tutorial walks through creating a Zenoh publisher client in edge and observing the payload at cloud.

## 1. Bring Up Routers And Cloud Receiver

```bash
docker compose up -d --build edge-router cloud-router cloud-service
```

Check cloud receiver logs:

```bash
docker compose logs -f cloud-service
```

Leave this running in one terminal.

## 2. Build A Minimal Edge Client

Create `edge_client.py` locally with the following code:

```python
import json
import time
import zenoh

locator = "tcp/localhost:17447"
keyexpr = "demo/edge/telemetry"

cfg = zenoh.Config()
cfg.insert_json5("mode", json.dumps("client"))
cfg.insert_json5("connect/endpoints", json.dumps([locator]))
cfg.insert_json5("scouting/multicast/enabled", "false")

with zenoh.open(cfg) as session:
    pub = session.declare_publisher(keyexpr)
    for i in range(10):
        payload = json.dumps({"source": "edge-client", "counter": i})
        pub.put(payload)
        print(f"sent: {payload}")
        time.sleep(1)
```

Install dependency:

```bash
python -m pip install eclipse-zenoh
```

Run the client:

```bash
python edge_client.py
```

## 3. Confirm Delivery In Cloud

In cloud-service logs you should see entries similar to:

```text
[cloud-service] recv kind=PUT key=demo/edge/telemetry payload={"source": "edge-client", "counter": 0}
```

This verifies the full edge -> edge-router -> cloud-router -> cloud-service path.

## 4. Use The Built-In Edge Service (Optional)

You can also run the bundled edge publisher container:

```bash
docker compose up -d edge-service
docker compose logs -f edge-service
```

## 5. Cleanup

```bash
docker compose down
```
