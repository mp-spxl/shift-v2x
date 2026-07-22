import logging
import os
import signal
import threading
import time

from shift2sdv import V2XClient, Sample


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

    keyexpr = os.environ.get("ZENOH_KEYEXPR", "demo/edge/**")
    firmware_keyexpr = os.environ.get("ZENOH_FIRMWARE_KEYEXPR", "demo/cloud/firmware")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with V2XClient() as client:

        while not client.is_connected():
            print("[cloud-service] Waiting for Zenoh session to be established...")
            time.sleep(0.5)

        # Declare queryable for firmware OTA requests (callback-driven, no thread needed)
        with client.queryable(firmware_keyexpr, firmware_ota_handler) as qbl:
            print(f"[cloud-service] Queryable declared on '{firmware_keyexpr}'")

            # Subscribe to edge telemetry in a separate thread
            def subscribe_thread():
                print(f"[cloud-service] Subscribing to '{keyexpr}'")
                with client.subscriber(keyexpr) as sub:
                    recv_count = 0
                    for sample in sub:
                        print(
                            f"[cloud-service] recv kind={sample.kind} key={sample.key_expr} payload={sample.payload}"
                        )
                        recv_count += 1
                        if stop:
                            break
                print(f"[cloud-service] Subscriber thread exiting (received {recv_count} samples)")

            thread = threading.Thread(target=subscribe_thread, daemon=True)
            thread.start()

            # Keep queryable active in main thread until stop signal
            try:
                while not stop:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass

            # Wait for subscriber thread to finish
            thread.join(timeout=5)

    print("[cloud-service] Stopped")


if __name__ == "__main__":
    main()
