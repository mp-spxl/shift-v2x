# Tutorial: Implementing a V2X Client

This tutorial walks through creating V2X clients using YAML configuration for declarative topic management.

## Prerequisites

Install the `shift2sdv` SDK:

```bash
python -m pip install -e libs/
```

## Create a Configuration File

Create a file named `config.yaml`:

```yaml
subscriptions:
  - demo/edge/telemetry
  - demo/edge/status

publications:
  - demo/cloud/commands
  - demo/cloud/logs
```

## Edge Service

Create `edge-service.py`:

```python
import time
from shift2sdv import V2XClient

def on_command(topic: str, data):
    """Unified callback for all subscribed topics."""
    print(f"[edge] received from {topic}: {data}")

def main():
    with V2XClient(
        locator="tcp/localhost:7447",
        config_path="config.yaml",
        subscription_callback=on_command
    ) as client:
        # Publishers are auto-initialized from config
        pub = client.get_publisher("demo/edge/telemetry")
        
        if pub:
            for i in range(10):
                payload = {"source": "edge-service", "counter": i}
                pub.put(payload)
                print(f"[edge] published: {payload}")
                time.sleep(1)
        else:
            print("Publisher not available")

if __name__ == "__main__":
    main()
```

## Cloud Service

Create `cloud-service.py`:

```python
import time
from shift2sdv import V2XClient

def on_telemetry(topic: str, data):
    """Handle all telemetry subscriptions with unified callback."""
    print(f"[cloud] received from {topic}: {data}")

def main():
    with V2XClient(
        locator="tcp/localhost:7448",
        config_path="config.yaml",
        subscription_callback=on_telemetry
    ) as client:
        print("[cloud] listening for telemetry...")
        try:
            # Keep listening until interrupted
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
```

## Run the Example

In one terminal, start the edge service:

```bash
export ZENOH_CONNECT=tcp/localhost:7447
python edge-service.py
```

In another terminal, start the cloud service:

```bash
export ZENOH_CONNECT=tcp/localhost:7448
python cloud-service.py
```

You should see:

**Edge service output:**
```
[edge] published: {'source': 'edge-service', 'counter': 0}
[edge] published: {'source': 'edge-service', 'counter': 1}
...
```

**Cloud service output:**
```
[cloud] listening for telemetry...
[cloud] received from demo/edge/telemetry: {'source': 'edge-service', 'counter': 0}
[cloud] received from demo/edge/telemetry: {'source': 'edge-service', 'counter': 1}
...
```

## Key Concepts

- **YAML Configuration** — Topics are defined in `config.yaml`, not hardcoded
- **Auto-initialization** — Subscribers and publishers are created automatically on client startup
- **Unified Callback** — All subscriptions route through `on_sample(topic, data)`
- **Publisher Access** — Use `client.get_publisher(topic)` to access auto-initialized publishers

See [YAML Configuration Guide](yaml-config.md) for more advanced patterns and examples.
