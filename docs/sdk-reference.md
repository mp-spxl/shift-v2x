# SDK Reference — `shift2sdv`

The `shift2sdv` package (`libs/shift2sdv/`) is a thin Python SDK that wraps the
[Eclipse Zenoh](https://zenoh.io) client library behind a clean, high-level interface.

## Installation

```bash
pip install -e libs/
```

The SDK depends on `eclipse-zenoh>=1.0.0` and Python 3.10+.

---

## `ShiftClient`

Main entry point. Manages the Zenoh session lifecycle.

```python
from shift2sdv import ShiftClient

with ShiftClient(locator="tcp/edge-router:7447") as client:
    ...
```

### Constructor parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `locator` | `str \| None` | `$ZENOH_CONNECT` or `tcp/localhost:7447` | Router endpoint |
| `connect_retries` | `int \| None` | `$ZENOH_CONNECT_RETRIES` or `30` | Max connection attempts |
| `connect_retry_delay` | `float \| None` | `$ZENOH_CONNECT_RETRY_DELAY_SEC` or `1.0` | Seconds between attempts |
| `log_level` | `str` | `"info"` | Zenoh internal log level |

### Methods

| Method | Returns | Description |
|---|---|---|
| `open()` | `ShiftClient` | Open the Zenoh session (called automatically by `__enter__`) |
| `close()` | `None` | Close the session |
| `publisher(key_expr)` | `Publisher` | Declare a publisher for the given key expression |
| `subscriber(key_expr, on_sample=None)` | `Subscriber` | Declare a subscriber (iterator or callback mode) |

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

### Iterator mode

```python
with client.subscriber("demo/edge/**") as sub:
    for sample in sub:
        print(sample.key_expr, sample.payload)
```

### Callback mode

```python
def handle(sample: Sample) -> None:
    print(sample.payload)

with client.subscriber("demo/edge/**", on_sample=handle) as sub:
    stop_event.wait()
```

---

## `Sample`

Dataclass returned by the subscriber. JSON payloads are decoded automatically.

| Field | Type | Description |
|---|---|---|
| `key_expr` | `str` | Key expression of the received sample |
| `payload` | `Any` | Decoded payload (`dict`/`list` for JSON, `str` otherwise) |
| `raw` | `str` | Raw string payload before decoding |
| `kind` | `Any` | Zenoh sample kind (e.g. `PUT`) |
