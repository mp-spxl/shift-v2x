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

    telemetry_vss_path = os.environ.get("TELEMETRY_VSS_PATH", "Vehicle/Powertrain/CombustionEngine/Speed")
    firmware_vss_path = os.environ.get("FIRMWARE_VSS_PATH", "Vehicle/OTA/Firmware")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with V2XClient() as client:

        def on_telemetry(sample: Sample) -> None:
            print(f"[cloud-service] telemetry from {sample.key_expr}: {sample.payload}")

        with client.subscribe_telemetry(telemetry_vss_path, on_sample=on_telemetry) as sub, \
             client.serve_query(firmware_vss_path, firmware_ota_handler) as qbl:
            print(f"[cloud-service] Subscribed to telemetry on '{telemetry_vss_path}'")
            print(f"[cloud-service] Serving queries on '{firmware_vss_path}'")

            try:
                while not stop:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass

    print("[cloud-service] Stopped")


if __name__ == "__main__":
    main()
