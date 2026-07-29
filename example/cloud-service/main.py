import logging
import os
import signal
import time
from typing import Any

from shift2sdv import V2XClient


def firmware_ota_handler(key_expr: str) -> dict:
    """Handle firmware OTA requests from edge devices."""
    return {
        "version": "2.0.0",
        "url": "http://cloud-service:8080/firmware/2.0.0.bin",
        "checksum": "abc123def456",
        "size_bytes": 1024000,
    }


def on_telemetry(topic: str, data: Any) -> None:
    """Handle incoming telemetry from edge devices."""
    print(f"[cloud-service] telemetry from {topic}: {data}")


def main() -> None:
    # Configure logging to show shift2sdv SDK logs
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    config_path = os.environ.get("V2X_CONFIG", "config.yaml")
    firmware_keyexpr = os.environ.get("ZENOH_FIRMWARE_KEYEXPR", "demo/cloud/firmware")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initialize client with YAML config for auto-initialized subscribers
    with V2XClient(config_path=config_path, subscription_callback=on_telemetry) as client:

        while not client.is_connected():
            print("[cloud-service] Waiting for Zenoh session to be established...")
            time.sleep(0.5)

        # Declare queryable for firmware OTA requests
        with client.queryable(firmware_keyexpr, firmware_ota_handler) as qbl:
            print(f"[cloud-service] Queryable declared on '{firmware_keyexpr}'")
            print("[cloud-service] Subscribed to telemetry topics from config")

            # Keep queryable active until stop signal
            try:
                while not stop:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass

    print("[cloud-service] Stopped")


if __name__ == "__main__":
    main()
