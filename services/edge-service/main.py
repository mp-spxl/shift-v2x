import json
import os
import signal
import time
from datetime import datetime, timezone

import zenoh


def build_config(locator: str) -> zenoh.Config:
    cfg = zenoh.Config()
    cfg.insert_json5("mode", json.dumps("client"))
    cfg.insert_json5("connect/endpoints", json.dumps([locator]))
    cfg.insert_json5("scouting/multicast/enabled", "false")
    return cfg


def open_session_with_retry(config: zenoh.Config, retries: int, delay_sec: float):
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            return zenoh.open(config)
        except Exception as exc:  # pragma: no cover - container startup race handling
            last_error = exc
            print(
                f"[edge-service] session open failed (attempt {attempt}/{retries}): {exc}"
            )
            time.sleep(delay_sec)
    raise last_error


def main() -> None:
    locator = os.environ.get("ZENOH_CONNECT", "tcp/edge-router:7447")
    keyexpr = os.environ.get("ZENOH_KEYEXPR", "demo/edge/telemetry")
    interval = float(os.environ.get("PUBLISH_INTERVAL_SEC", "1.0"))
    service_name = os.environ.get("EDGE_SERVICE_NAME", "edge-service")
    connect_retries = int(os.environ.get("ZENOH_CONNECT_RETRIES", "30"))
    connect_retry_delay = float(os.environ.get("ZENOH_CONNECT_RETRY_DELAY_SEC", "1.0"))

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    config = build_config(locator)
    zenoh.init_log_from_env_or("info")

    print(f"[edge-service] Connecting to {locator}")
    with open_session_with_retry(config, connect_retries, connect_retry_delay) as session:
        publisher = session.declare_publisher(keyexpr)
        counter = 0
        print(f"[edge-service] Publishing on '{keyexpr}' every {interval}s")

        while not stop:
            payload = {
                "service": service_name,
                "counter": counter,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "temperature_c": round(20.0 + (counter % 10) * 0.35, 2),
            }
            raw = json.dumps(payload)
            publisher.put(raw)
            print(f"[edge-service] put {raw}")
            counter += 1
            time.sleep(interval)

    print("[edge-service] Stopped")


if __name__ == "__main__":
    main()
