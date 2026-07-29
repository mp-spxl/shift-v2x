# V2XClient YAML Configuration

## Overview

The `V2XClient` now supports YAML configuration files for auto-initializing subscribers and publishers. This simplifies setup when you have a fixed set of topics and enables centralized topic management.

## YAML Configuration Format

Create a YAML file with `subscriptions` and `publications` lists:

```yaml
subscriptions:
  - demo/edge/telemetry
  - demo/edge/status
  - demo/edge/events

publications:
  - demo/cloud/commands
  - demo/cloud/logs
  - demo/cloud/firmware
```

## Usage

### Basic Setup

```python
from shift2sdv import V2XClient

def handle_sample(topic: str, data):
    """Unified callback for all subscribers.
    
    Parameters
    ----------
    topic : str
        The subscription topic (key expression)
    data : Any
        The parsed payload (JSON dict/list if applicable, otherwise raw string)
    """
    print(f"[{topic}] {data}")

with V2XClient(config_path="config.yaml", subscription_callback=handle_sample) as client:
    # Subscribers are auto-initialized
    # Publishers are auto-initialized
    
    # Access publishers by topic
    pub = client.get_publisher("demo/cloud/commands")
    if pub:
        pub.put({"command": "start"})
```

## Subscribers

**Auto-initialization:** All topics listed in `subscriptions` are automatically initialized when the client opens in **callback mode only**. Messages are delivered to the `subscription_callback` with `(topic, data)` arguments.

**Callback mode only:** Config-based subscribers do not support iterator mode. All subscriptions must use the unified `subscription_callback`. For iterator-mode subscribers, use manual `client.subscriber(topic)` instead.

**Data parsing:** Payloads are automatically parsed:
- If the payload is JSON, it's parsed into a `dict` or `list`
- If JSON parsing fails, the payload is returned as a string
- The callback handles different Zenoh payload formats transparently

**Payload format handling:** The SDK handles multiple payload encodings:
- Already-parsed dict objects
- String payloads (parsed as JSON when possible)
- Zenoh `Payload` objects with `to_string()` method
- Direct string conversion as fallback

This ensures compatibility across different Zenoh versions.

## Publishers

**Recommended approaches:**

### Option 1: Access via `get_publisher()` (simplest)
```python
pub = client.get_publisher("demo/cloud/commands")
if pub:
    pub.put({"status": "ready"})
```

### Option 2: Create custom wrapper
```python
class AppPublishers:
    def __init__(self, client):
        self.commands = client.get_publisher("demo/cloud/commands")
        self.logs = client.get_publisher("demo/cloud/logs")

with V2XClient(config_path="config.yaml", subscription_callback=handle_sample) as client:
    pub = AppPublishers(client)
    pub.commands.put({"action": "init"})
```

### Option 3: Manual publisher initialization
For publishers not in the config, create them manually as before:

```python
with V2XClient(config_path="config.yaml", subscription_callback=handle_sample) as client:
    # Auto-initialized from config
    cmd_pub = client.get_publisher("demo/cloud/commands")
    
    # Manual initialization for non-config topics
    with client.publisher("demo/cloud/custom") as custom_pub:
        custom_pub.put({"data": "value"})
```

## Configuration with Environment

Combine YAML config with environment variables for flexibility:

```python
import os

config_file = os.environ.get("V2X_CONFIG", "config.yaml")
with V2XClient(config_path=config_file, subscription_callback=handle_sample) as client:
    # ...
```

Then run with: `V2X_CONFIG=prod-config.yaml python app.py`

## Lifecycle

- **Initialization:** When `open()` is called (or context manager enters), the config is loaded and all subscribers/publishers are created.
- **Cleanup:** When `close()` is called (or context manager exits), all auto-initialized subscribers and publishers are properly closed.
- **Errors:** If a subscriber or publisher fails to initialize, an error is logged but the client continues with other topics.

## Example Services

The example services demonstrate YAML configuration usage:

### Cloud Service
Subscribes to edge telemetry and publishes commands/logs via callback-driven reception.
```python
def on_telemetry(topic: str, data):
    print(f"[cloud-service] telemetry from {topic}: {data}")

with V2XClient(config_path="config-cloud.yaml", subscription_callback=on_telemetry) as client:
    # Subscribers auto-initialized and listening
    # Queryable for firmware OTA requests
    pass
```

### Edge Service
Publishes telemetry and subscribes to commands for reactive operations.
```python
with V2XClient(config_path="config-edge.yaml") as client:
    pub = client.get_publisher("demo/edge/telemetry")
    if pub:
        pub.put({"status": "ready"})
```

### Docker Deployment

Services use volume mounts for config files:
```yaml
edge-service:
  environment:
    V2X_CONFIG: /app/edge-service/config.yaml
  volumes:
    - ./edge-service/config.yaml:/app/edge-service/config.yaml:ro
```

This allows config updates without rebuilding the container.

## Troubleshooting

**Config file not found:** Ensure `config_path` is relative to the working directory or is an absolute path.

**Callback errors:** Errors in `subscription_callback` callbacks are logged but don't stop the subscriber. Check logs for details.

**Payload parsing issues:** If you see unexpected data types, check the Zenoh router's payload encoding and Zenoh version compatibility.
