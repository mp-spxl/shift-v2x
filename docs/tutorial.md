# Tutorial: Implementing a V2X Client

This tutorial walks through creating V2X clients using the `shift2sdv` SDK.

## Prerequisites

Install the `shift2sdv` SDK:

```bash
export SDK_VERSION=0.1.0
python -m pip install "https://github.com/mp-spxl/shift-v2x/releases/download/v${SDK_VERSION}/shift2sdv-${SDK_VERSION}-py3-none-any.whl"
```

Set the required environment variables:

```bash
export ZENOH_CONFIG_URI=file:///etc/zenoh/client.json5
export V2X_TYPE=v2c
export VEHICLE_ID=VIN123456789
```

All key expressions are automatically prefixed with `v2x/<V2X_TYPE>/vehicle/<VEHICLE_ID>/` so your code only needs to specify the suffix.

## Edge Service

Create `edge-service.py`:

```python
import time
from shift2sdv import V2XClient

def main():
    with V2XClient() as client:
        with client.publisher("demo/edge/telemetry") as pub:
            for i in range(10):
                payload = {"source": "edge-service", "counter": i}
                pub.put(payload)
                # publishes to: vehicles/VIN123456789/v2c/demo/edge/telemetry
                print(f"[edge] published: {payload}")
                time.sleep(1)

if __name__ == "__main__":
    main()
```

## Cloud Service

Create `cloud-service.py`:

```python
import time
from shift2sdv import Sample, V2XClient

def main():
    with V2XClient() as client:

        def on_telemetry(sample: Sample) -> None:
            print(f"[cloud] received from {sample.key_expr}: {sample.payload}")

        with client.subscriber("demo/edge/**", on_sample=on_telemetry) as sub:
            # subscribes to: vehicles/VIN123456789/v2c/demo/edge/**
            print("[cloud] listening for telemetry...")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass

if __name__ == "__main__":
    main()
```

## Run the code

In one terminal, start the edge service:

```bash
export ZENOH_CONFIG_URI=file:///etc/zenoh/client.json5
export V2X_TYPE=v2c
export VEHICLE_ID=VIN123456789
python edge-service.py
```

In another terminal, start the cloud service:

```bash
export ZENOH_CONFIG_URI=file:///etc/zenoh/client.json5
export V2X_TYPE=v2c
export VEHICLE_ID=VIN123456789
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
[cloud] received from vehicles/VIN123456789/v2c/demo/edge/telemetry: {'source': 'edge-service', 'counter': 0}
[cloud] received from vehicles/VIN123456789/v2c/demo/edge/telemetry: {'source': 'edge-service', 'counter': 1}
...
```

## Key Concepts

- **Explicit topics** — Topics are passed directly when creating publishers and subscribers
- **Automatic prefix** — `vehicles/<VEHICLE_ID>/<V2X_TYPE>/` is prepended to every key expression
- **Context managers** — `publisher()` and `subscriber()` should be used as context managers to ensure clean teardown
- **Callback or iterator** — Subscribers support both callback mode (`on_sample=`) and iterator mode

See [SDK Reference](sdk-reference.md) for the complete API.
