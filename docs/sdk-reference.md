# SDK Reference — `shift2sdv`

The `shift2sdv` package (`libs/shift2sdv/`) is a thin SDK that wraps the
[Eclipse Zenoh](https://zenoh.io) client library behind a clean, high-level interface.
Currently, the SDK is developed in Python.

## Installation

```bash
pip install -e libs/
```

The SDK depends on `eclipse-zenoh>=1.0.0` and Python 3.10+.

See [API Specification](api-spec.md) for the AsyncAPI (pub/sub channels) and
OpenAPI (query surface) documents describing this topic hierarchy.

---

## `V2XClient`

Main entry point. Manages the Zenoh session lifecycle.

```python
from shift2sdv import V2XClient

with V2XClient() as client:
    ...
```

### Topic hierarchy

The convenience methods below (`publish_<service-type>()` / `subscribe_<service-type>()`,
`query()`, `serve_query()`) build and validate topics inline with the
[COVESA VSS/VDM](https://covesa.github.io/vehicle_signal_specification/) conventions:

```
vehicles/<vehicle-id>/<v2x-type>/<service-type>/<sub-path>
```

| Segment | Description | Allowed values |
|---|---|---|
| `vehicle-id` | Unique vehicle identifier (VIN or OEM-specific) | any non-empty string, e.g. `WVWZZZ1JZXW000001` |
| `v2x-type` | V2X communication channel | `v2cloud`, `v2i`, `v2v`, `v2p` |
| `service-type` | Functional category of the exchanged information | `telemetry`, `command`, `alert`, `query`, `event` |
| `sub-path` | VSS path identifying the vehicle signal/resource | must start with `Vehicle` and use PascalCase, `/`-separated segments, e.g. `Vehicle/Chassis/SteeringWheel/Angle` |

Invalid `v2x-type`/`service-type`/`sub-path` values raise `ValueError` — see
`libs/shift2sdv/topics.py` for the validators (also importable as
`shift2sdv.V2X_TYPES` / `shift2sdv.SERVICE_TYPES`).

The low-level `publisher()`, `subscriber()`, `queryable()`, and `query_data()` methods
described below are unaffected: they keep the original 3-segment prefix
(`vehicles/<vehicle_id>/<v2x_type>/<key_expr>`) for custom, non-VSS key expressions.

### Constructor parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `zenoh_config_uri` | `str \| None` | `$ZENOH_CONFIG_URI` | URI to the Zenoh client config file (e.g. `file:///etc/zenoh/client.json5`) |
| `v2x_type` | `str \| None` | `$V2X_TYPE` | V2X communication type, one of `v2cloud`, `v2i`, `v2v`, `v2p`; validated at construction time |
| `vehicle_id` | `str \| None` | `$VEHICLE_ID` | Vehicle identifier used in the key prefix |
| `log_level` | `str` | `"info"` | Zenoh internal log level |

### Methods

| Method | Returns | Description |
|---|---|---|
| `open()` | `V2XClient` | Open the Zenoh session (called automatically by `__enter__`) |
| `close()` | `None` | Close the session |
| `is_connected()` | `bool` | Check if session is currently open |
| `publisher(key_expr)` | `Publisher` | Declare a publisher for the given raw key expression |
| `subscriber(key_expr, on_sample=None)` | `Subscriber` | Declare a subscriber (iterator or callback mode) |
| `queryable(key_expr, handler)` | `Queryable` | Declare a queryable for request-reply patterns |
| `query_data(key_expr, timeout_sec=5.0)` | `Any` | Query data and collect first response |
| `publish_telemetry(vss_path)` | `Publisher` | Publisher for the `telemetry` service-type |
| `subscribe_telemetry(vss_path, on_sample=None)` | `Subscriber` | Subscriber for the `telemetry` service-type |
| `publish_command(vss_path)` | `Publisher` | Publisher for the `command` service-type |
| `subscribe_command(vss_path, on_sample=None)` | `Subscriber` | Subscriber for the `command` service-type |
| `publish_alert(vss_path)` | `Publisher` | Publisher for the `alert` service-type |
| `subscribe_alert(vss_path, on_sample=None)` | `Subscriber` | Subscriber for the `alert` service-type |
| `publish_event(vss_path)` | `Publisher` | Publisher for the `event` service-type |
| `subscribe_event(vss_path, on_sample=None)` | `Subscriber` | Subscriber for the `event` service-type |
| `query(vss_path, timeout_sec=5.0)` | `Any` | Request-side of the `query` service-type (wraps `query_data`) |
| `serve_query(vss_path, handler)` | `Queryable` | Reply-side of the `query` service-type (wraps `queryable`) |

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `ZENOH_CONFIG_URI` | (required) | URI to the Zenoh client config file |
| `VEHICLE_ID` | `""` | Vehicle identifier used in the key prefix |
| `V2X_TYPE` | (required unless passed to constructor) | V2X communication channel |

### Per-service-type usage

```python
with V2XClient() as client:
    with client.publish_telemetry("Vehicle/Chassis/SteeringWheel/Angle") as pub:
        pub.put({"angle_deg": 12.5})

    with client.subscribe_command("Vehicle/Cabin/Door/Row1/Left/IsOpen") as sub:
        for sample in sub:
            print(sample.payload)

    with client.serve_query("Vehicle/OTA/Firmware", lambda key: {"version": "2.0.0"}) as qbl:
        ...

    firmware = client.query("Vehicle/OTA/Firmware")
```

### Raw key expression prefix (low-level methods)

Key expressions passed to `publisher()`, `subscriber()`, `queryable()`, and `query_data()`
are prefixed with `vehicles/<vehicle_id>/<v2x_type>/` before being registered with Zenoh:

```
publisher("demo/edge/telemetry")
# resolves to: vehicles/<VEHICLE_ID>/<V2X_TYPE>/demo/edge/telemetry
```

---

## `Publisher`


Wraps a declared Zenoh publisher. Use as a context manager.

```python
with client.publisher("demo/edge/telemetry") as pub:
    pub.put({"temperature_c": 21.5, "counter": 0})
```

### `put(payload)`

Publish a message. `payload` may be:

- `dict` or `list` — serialised to JSON automatically
- `str` — published as-is
- `bytes` — decoded to UTF-8 and published

---

## `Subscriber`

Wraps a declared Zenoh subscriber. Use as a context manager.

### Callback mode

```python
def handle(sample: Sample) -> None:
    print(sample.payload)

with client.subscriber("demo/edge/**", on_sample=handle) as sub:
    stop_event.wait()
```

### Iterator mode

```python
with client.subscriber("demo/edge/**") as sub:
    for sample in sub:
        print(sample.payload)
```

---

## `Sample`

Dataclass returned by the subscriber. JSON payloads are decoded automatically.

| Field | Type | Description |
|---|---|---|
| `key_expr` | `str` | Full key expression of the received sample (including prefix) |
| `payload` | `Any` | Decoded payload (`dict`/`list` for JSON, `str` otherwise) |
| `raw` | `str` | Raw string payload before decoding |
| `kind` | `Any` | Zenoh sample kind (e.g. `PUT`) |
