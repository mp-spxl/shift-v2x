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

with V2XClient(locator="tcp/edge-router:7447") as client:
    ...
```

### Constructor parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `locator` | `str \| None` | `$ZENOH_CONNECT` or `tcp/localhost:7447` | Router endpoint |
| `config_path` | `str \| None` | `None` | Path to YAML config file with subscriptions/publications lists |
| `subscription_callback` | `Callable[[str, Any], None] \| None` | `None` | Unified callback for auto-initialized subscribers; called with `(topic, data)` |
| `connect_retries` | `int \| None` | `$ZENOH_CONNECT_RETRIES` or `30` | Max connection attempts |
| `connect_retry_delay` | `float \| None` | `$ZENOH_CONNECT_RETRY_DELAY_SEC` or `1.0` | Seconds between attempts |
| `log_level` | `str` | `"info"` | Zenoh internal log level |

### Methods

| Method | Returns | Description |
|---|---|---|
| `open()` | `V2XClient` | Open the Zenoh session (called automatically by `__enter__`); loads and initializes config if `config_path` provided |
| `close()` | `None` | Close the session and all auto-initialized subscribers/publishers |
| `is_connected()` | `bool` | Check if session is currently open |
| `publisher(key_expr)` | `Publisher` | Declare a publisher for the given key expression |
| `subscriber(key_expr, on_sample=None)` | `Subscriber` | Declare a subscriber (iterator or callback mode) |
| `queryable(key_expr, handler)` | `Queryable` | Declare a queryable for request-reply patterns |
| `query_data(key_expr, timeout_sec=5.0)` | `Any` | Query data and collect first response |
| `get_subscriber(topic)` | `Subscriber \| None` | Get auto-initialized subscriber by topic (callback mode only) |
| `get_publisher(topic)` | `Publisher \| None` | Get auto-initialized publisher by topic |

**Note:** Auto-initialized subscribers (from YAML config) operate in callback mode only. They deliver messages to the unified `subscription_callback`. For iterator-mode subscribers, use manual `client.subscriber(topic)` without `subscription_callback`.

---

## YAML Configuration

For centralized topic management and auto-initialization, use a YAML config file:

```yaml
subscriptions:
  - demo/edge/telemetry
  - demo/edge/status

publications:
  - demo/cloud/commands
  - demo/cloud/logs
```


### Environment Variables

The `V2XClient` respects the following environment variables for configuration:

| Variable | Type | Default | Description |
|---|---|---|---|
| `ZENOH_CONNECT` | `str` | `tcp/localhost:7447` | Zenoh router endpoint (used as `locator` if not explicitly provided) |
| `ZENOH_CONNECT_RETRIES` | `int` | `30` | Number of connection retry attempts |
| `ZENOH_CONNECT_RETRY_DELAY_SEC` | `float` | `1.0` | Delay in seconds between connection retry attempts |
| `V2X_CONFIG` | `str` | (none) | Path to YAML configuration file |

Example usage:

```bash
export ZENOH_CONNECT="tcp/cloud-router:7448"
export ZENOH_CONNECT_RETRIES="50"
export ZENOH_CONNECT_RETRY_DELAY_SEC="2.0"
export V2X_CONFIG="config.yaml"

python app.py
```

---

### HTTP Methods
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

Iterator mode blocks and iterates through received samples. This mode is useful for synchronous processing. Note that auto-initialized subscribers from YAML config use callback mode exclusively.

---

## `Sample`

Dataclass returned by the subscriber. JSON payloads are decoded automatically.

| Field | Type | Description |
|---|---|---|
| `key_expr` | `str` | Key expression of the received sample |
| `payload` | `Any` | Decoded payload (`dict`/`list` for JSON, `str` otherwise) |
| `raw` | `str` | Raw string payload before decoding |
| `kind` | `Any` | Zenoh sample kind (e.g. `PUT`) |
