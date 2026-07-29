import logging
import os
import signal
import time
from datetime import datetime, timezone

from shift2sdv import V2XClient


def main() -> None:
    # Configure logging to show shift2sdv SDK logs
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    config_path = os.environ.get("V2X_CONFIG", "config.yaml")
    interval = float(os.environ.get("PUBLISH_INTERVAL_SEC", "1.0"))
    service_name = os.environ.get("EDGE_SERVICE_NAME", "edge-service")
    firmware_keyexpr = os.environ.get("ZENOH_FIRMWARE_KEYEXPR", "demo/cloud/firmware")
    telemetry_topic = os.environ.get("TELEMETRY_TOPIC", "demo/edge/telemetry")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initialize client with YAML config for auto-initialized publishers
    with V2XClient(config_path=config_path) as client:

        while not client.is_connected():
            print("[edge-service] Waiting for Zenoh session to be established...")
            time.sleep(0.5)

        # Query firmware OTA info via Zenoh queryable
        try:
            print(f"[edge-service] Querying firmware from '{firmware_keyexpr}'...")
            firmware = client.query_data(firmware_keyexpr)
            print(f"[edge-service] Firmware info received: {firmware}")
        except Exception as e:
            print(f"[edge-service] Firmware query failed (expected if cloud-service not running): {e}")

        # Get auto-initialized publisher for telemetry
        pub = client.get_publisher(telemetry_topic)
        if not pub:
            # Fallback: create publisher if not in config
            pub = client.publisher(telemetry_topic)
            print(f"[edge-service] Created fallback publisher on '{telemetry_topic}'")
        else:
            print(f"[edge-service] Using auto-initialized publisher on '{telemetry_topic}'")

        counter = 0
        print(f"[edge-service] Publishing on '{telemetry_topic}' every {interval}s")

        try:
            while not stop:
                payload = {
                    "service": service_name,
                    "counter": counter,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "temperature_c": round(20.0 + (counter % 10) * 0.35, 2),
                }
                
                pub.put(payload)
                print(f"[edge-service] published: {payload}")
                
                counter += 1
                time.sleep(interval)
        except KeyboardInterrupt:
            pass

    print("[edge-service] Stopped")


if __name__ == "__main__":
    main()
