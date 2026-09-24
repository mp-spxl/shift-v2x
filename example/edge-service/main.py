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

    interval = float(os.environ.get("PUBLISH_INTERVAL_SEC", "1.0"))
    app_name = os.environ.get("EDGE_APP_NAME", "edge-app")
    firmware_vss_path = os.environ.get("FIRMWARE_VSS_PATH", "Vehicle/OTA/Firmware")
    telemetry_vss_path = os.environ.get("TELEMETRY_VSS_PATH", "Vehicle/Powertrain/CombustionEngine/Speed")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with V2XClient() as client:

        # Request firmware OTA info via the "query" service-type
        try:
            print(f"[edge-service] Querying firmware from '{firmware_vss_path}'...")
            firmware = client.query(firmware_vss_path)
            print(f"[edge-service] Firmware info received: {firmware}")
        except Exception as e:
            print(f"[edge-service] Firmware query failed (expected if cloud-service not running): {e}")

        with client.publish_telemetry(telemetry_vss_path) as pub:
            counter = 0
            print(f"[edge-service] Publishing telemetry on '{telemetry_vss_path}' every {interval}s")

            try:
                while not stop:
                    payload = {
                        "service": app_name,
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
