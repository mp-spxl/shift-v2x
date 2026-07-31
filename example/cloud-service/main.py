import logging
import os
import signal
import time

from shift2sdv import Sample, V2XClient


def firmware_ota_handler(key_expr: str) -> dict:
    """Handle firmware OTA requests from edge devices."""
    return {
        "version": "2.0.0",
        "url": "http://cloud-service:8080/firmware/2.0.0.bin",
        "checksum": "abc123def456",
        "size_bytes": 1024000,
    }


def main() -> None:
    # Configure logging to show shift2sdv SDK logs
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    telemetry_keyexpr = os.environ.get("TELEMETRY_KEYEXPR", "demo/edge/**")
    firmware_keyexpr = os.environ.get("ZENOH_FIRMWARE_KEYEXPR", "demo/cloud/firmware")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with V2XClient() as client:

        def on_telemetry(sample: Sample) -> None:
            print(f"[cloud-service] telemetry from {sample.key_expr}: {sample.payload}")

        with client.subscriber(telemetry_keyexpr, on_sample=on_telemetry) as sub, \
             client.queryable(firmware_keyexpr, firmware_ota_handler) as qbl:
            print(f"[cloud-service] Subscribed to '{telemetry_keyexpr}'")
            print(f"[cloud-service] Queryable declared on '{firmware_keyexpr}'")

            try:
                while not stop:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass

    print("[cloud-service] Stopped")


if __name__ == "__main__":
    main()
