# Tutorial: Using the V2X Client

This tutorial walks through intgrating a V2X client using the `shift2sdv` SDK.

## Prerequisites

Install the `shift2sdv` SDK:

```bash
export SDK_VERSION=0.1.0
python -m pip install "https://github.com/mp-spxl/shift-v2x/releases/download/v${SDK_VERSION}/shift2sdv-${SDK_VERSION}-py3-none-any.whl"
```

Set the required environment variables:

```bash
export ZENOH_CONFIG_URI=file:///etc/zenoh/client.json5
export V2X_TYPE=v2cloud
export VEHICLE_ID=VIN123456789
```

`V2X_TYPE` must be one of `v2cloud`, `v2i`, `v2v`, `v2p`. Every topic is built as
`vehicles/<VEHICLE_ID>/<V2X_TYPE>/<service-type>/<vss-path>`, where `service-type`
is one of `telemetry`, `command`, `alert`, `query`, `event`, and `vss-path` is a
[VSS](https://covesa.github.io/vehicle_signal_specification/) path rooted at `Vehicle`
(e.g. `Vehicle/Chassis/SteeringWheel/Angle`).

## Edge Service

Create `edge-service.py`:

```python
import time
from shift2sdv import V2XClient

def main():
    with V2XClient() as client:
        with client.publish_telemetry("Vehicle/Powertrain/CombustionEngine/Speed") as pub:
            for i in range(10):
                payload = {"source": "edge-service", "counter": i}
                pub.put(payload)
                # publishes to: vehicles/VIN123456789/v2cloud/telemetry/Vehicle/Powertrain/CombustionEngine/Speed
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

        with client.subscribe_telemetry("Vehicle/Powertrain/CombustionEngine/Speed", on_sample=on_telemetry) as sub:
            # subscribes to: vehicles/VIN123456789/v2cloud/telemetry/Vehicle/Powertrain/CombustionEngine/Speed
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
export V2X_TYPE=v2cloud
export VEHICLE_ID=VIN123456789
python edge-service.py
```

In another terminal, start the cloud service:

```bash
export ZENOH_CONFIG_URI=file:///etc/zenoh/client.json5
export V2X_TYPE=v2cloud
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
[cloud] received from vehicles/VIN123456789/v2cloud/telemetry/Vehicle/Powertrain/CombustionEngine/Speed: {'source': 'edge-service', 'counter': 0}
[cloud] received from vehicles/VIN123456789/v2cloud/telemetry/Vehicle/Powertrain/CombustionEngine/Speed: {'source': 'edge-service', 'counter': 1}
...
```

## Key Concepts

- **COVESA-aligned topics** — `vehicles/<VEHICLE_ID>/<V2X_TYPE>/<service-type>/<vss-path>` is built and validated by `publish_<service-type>()`/`subscribe_<service-type>()`
- **Context managers** — publishers, subscribers and queryables should be used as context managers to ensure clean teardown
- **Callback or iterator** — Subscribers support both callback mode (`on_sample=`) and iterator mode
- **Low-level escape hatch** — `publisher()`/`subscriber()`/`queryable()`/`query_data()` remain available for custom, non-VSS key expressions

See [SDK Reference](sdk-reference.md) for the complete API and [API Specification](api-spec.md) for the AsyncAPI/OpenAPI documents.
