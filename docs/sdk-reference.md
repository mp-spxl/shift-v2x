# SDK Reference — `shift2sdv`

The `shift2sdv` package (`libs/shift2sdv/`) is a thin SDK that wraps the
[Eclipse Zenoh](https://zenoh.io) client library behind a clean, high-level interface.
Currently, the SDK is developed in Python.

## Installation

```bash
pip install -e libs/
```

The SDK depends on `eclipse-zenoh>=1.0.0` and Python 3.10+.

---

## `V2XClient`

Main entry point. Manages the Zenoh session lifecycle.

```python
from shift2sdv import V2XClient

with V2XClient() as client:
    ...
```

All key expressions passed to `publisher()`, `subscriber()`, `queryable()`, and `query_data()` are automatically prefixed with `v2x/<v2x_type>/vehicle/<vehicle_id>/` before being registered with Zenoh.

### Constructor parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `zenoh_config_uri` | `str \| None` | `$ZENOH_CONFIG_URI` | URI to the Zenoh client config file (e.g. `file:///etc/zenoh/client.json5`) |
| `v2x_type` | `str \| None` | `$V2X_TYPE` | V2X communication type (e.g. `v2c`, `v2i`) used in the key prefix |
| `vehicle_id` | `str \| None` | `$VEHICLE_ID` | Vehicle identifier used in the key prefix |
| `log_level` | `str` | `"info"` | Zenoh internal log level |

### Methods

| Method | Returns | Description |
|---|---|---|
| `open()` | `V2XClient` | Open the Zenoh session (called automatically by `__enter__`) |
| `close()` | `None` | Close the session |
| `is_connected()` | `bool` | Check if session is currently open |
| `publisher(key_expr)` | `Publisher` | Declare a publisher for the given key expression |
| `subscriber(key_expr, on_sample=None)` | `Subscriber` | Declare a subscriber (iterator or callback mode) |
| `queryable(key_expr, handler)` | `Queryable` | Declare a queryable for request-reply patterns |
| `query_data(key_expr, timeout_sec=5.0)` | `Any` | Query data and collect first response |

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `ZENOH_CONFIG_URI` | (required) | URI to the Zenoh client config file |
| `V2X_TYPE` | `""` | V2X communication type used in the key prefix |
| `VEHICLE_ID` | `""` | Vehicle identifier used in the key prefix |

### Key expression prefix

Every key expression is automatically expanded before use:

```
publisher("demo/edge/telemetry")
# resolves to: v2x/<V2X_TYPE>/vehicle/<VEHICLE_ID>/demo/edge/telemetry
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
