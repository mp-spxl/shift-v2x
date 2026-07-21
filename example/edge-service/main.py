import os
import signal
import time
from datetime import datetime, timezone

from shift2sdv import ShiftClient


def main() -> None:
    keyexpr = os.environ.get("ZENOH_KEYEXPR", "demo/edge/telemetry")
    interval = float(os.environ.get("PUBLISH_INTERVAL_SEC", "1.0"))
    service_name = os.environ.get("EDGE_SERVICE_NAME", "edge-service")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with ShiftClient() as client:
        with client.publisher(keyexpr) as pub:
            counter = 0
            print(f"[edge-service] Publishing on '{keyexpr}' every {interval}s")

            while not stop:
                payload = {
                    "service": service_name,
                    "counter": counter,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "temperature_c": round(20.0 + (counter % 10) * 0.35, 2),
                }
                pub.put(payload)
                print(f"[edge-service] put {payload}")
                counter += 1
                time.sleep(interval)

    print("[edge-service] Stopped")


if __name__ == "__main__":
    main()
