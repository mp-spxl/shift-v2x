# SDK Reference — `shift2sdv`

The `shift2sdv` package (`libs/shift2sdv/`) is a thin Python SDK that wraps the
[Eclipse Zenoh](https://zenoh.io) client library behind a clean, high-level interface.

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

with V2XClient(locator="tcp/edge-router:7447") as client:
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
| `open()` | `V2XClient` | Open the Zenoh session (called automatically by `__enter__`) |
| `close()` | `None` | Close the session |
| `publisher(key_expr)` | `Publisher` | Declare a publisher for the given key expression |
| `subscriber(key_expr, on_sample=None)` | `Subscriber` | Declare a subscriber (iterator or callback mode) |
| `info()` | `dict` | Fetch router info via HTTP API |
| `http_get(key_expr)` | `Any` | Query data via HTTP GET |
| `http_put(key_expr, payload)` | `None` | Publish data via HTTP PUT |

### HTTP API Methods

The client can interact with Zenoh routers via HTTP when the HTTP plugin is enabled. These methods are available but will fail if the router doesn't have HTTP support:

```python
# Get router info
info = client.info()
print(info)  # {'version': '...', 'mode': 'router', ...}

# Query data (HTTP GET)
data = client.http_get("demo/edge/telemetry")

# Publish data (HTTP PUT)
client.http_put("demo/edge/telemetry", {"temperature_c": 21.5})
```

HTTP ports are automatically derived from the Zenoh locator: TCP port `P` maps to HTTP port `P + 553`.
For example, `tcp/localhost:7447` → `http://localhost:8000`.

!!! note
    HTTP support requires building a custom Zenoh image with the [HTTP plugin](https://github.com/eclipse-zenoh/zenoh/tree/main/plugins/zenoh-plugin-http) enabled. The default docker-compose setup uses the standard `eclipse/zenoh:latest` image without HTTP support.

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
