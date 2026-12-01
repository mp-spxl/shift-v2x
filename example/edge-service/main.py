import json
import logging
import os
import signal
import time
from contextlib import ExitStack
from datetime import datetime, timezone

from shift2sdv import V2XClient

from dashboard_mapping import build_dashboard_message


def _dashboard_integration_enabled() -> bool:
    value = os.environ.get("SHIFT2SDV_DASHBOARD_ENABLED", "false").strip().lower()
    if value not in {"1", "true", "yes", "on", "0", "false", "no", "off"}:
        raise ValueError("SHIFT2SDV_DASHBOARD_ENABLED must be a boolean value")
    return value in {"1", "true", "yes", "on"}


def _open_shift2sdv_session():
    import zenoh

    from zenoh_common.zenoh_config import build_zenoh_config

    endpoint = os.environ.get("SHIFT2SDV_ZENOH_ENDPOINT", "tls/zenoh.local:7448")
    key_expr = os.environ.get("SHIFT2SDV_KEYEXPR", "shift2sdv/edge/vss/raw")
    role = os.environ.get("SHIFT2SDV_ZENOH_ROLE", "vss_bridge").strip()
    if not role:
        raise ValueError("SHIFT2SDV_ZENOH_ROLE must not be empty")
    config = build_zenoh_config(endpoint, role=role)
    session = zenoh.open(config)
    return session, key_expr


def main() -> None:
    example_started_at = datetime.now(timezone.utc)

    # Configure logging to show shift2sdv SDK logs
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    interval = float(os.environ.get("PUBLISH_INTERVAL_SEC", "1.0"))
    app_name = os.environ.get("EDGE_APP_NAME", "edge-app")
    firmware_vss_path = os.environ.get("FIRMWARE_VSS_PATH", "Vehicle/OTA/Firmware")
    telemetry_vss_path = os.environ.get("TELEMETRY_VSS_PATH", "Vehicle/Powertrain/CombustionEngine/Speed")
    vehicle_id = os.environ.get("VEHICLE_ID", "VIN123456789")
    dashboard_enabled = _dashboard_integration_enabled()

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with ExitStack() as stack:
        client = stack.enter_context(V2XClient())

        # Request firmware OTA info via the "query" service-type
        try:
            print(f"[edge-service] Querying firmware from '{firmware_vss_path}'...")
            firmware = client.query(firmware_vss_path)
            print(f"[edge-service] Firmware info received: {firmware}")
        except Exception as e:
            print(f"[edge-service] Firmware query failed (expected if cloud-service not running): {e}")

        pub = stack.enter_context(client.publish_telemetry(telemetry_vss_path))
        dashboard_session = None
        dashboard_key_expr = None
        dashboard_session_id = None
        if dashboard_enabled:
            if not vehicle_id.strip():
                raise ValueError("VEHICLE_ID is required for SHIFT2SDV dashboard integration")
            dashboard_session, dashboard_key_expr = _open_shift2sdv_session()
            stack.callback(dashboard_session.close)
            dashboard_session_id = example_started_at.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
            print(
                "[edge-service] SHIFT2SDV dashboard publishing enabled "
                f"for session '{dashboard_session_id}' "
                f"as role '{os.environ.get('SHIFT2SDV_ZENOH_ROLE', 'vss_bridge')}' "
                f"on '{dashboard_key_expr}'"
            )

        counter = 0
        print(f"[edge-service] Publishing telemetry on '{telemetry_vss_path}' every {interval}s")

        try:
            while not stop:
                timestamp = datetime.now(timezone.utc)
                speed_kph = round(20.0 + (counter % 10) * 3.5, 2)
                payload = {
                    "service": app_name,
                    "counter": counter,
                    "timestamp": timestamp.isoformat(),
                    "speed_kph": speed_kph,
                }

                pub.put(payload)
                print(f"[edge-service] published: {payload}")

                if (
                    dashboard_session is not None
                    and dashboard_key_expr is not None
                    and dashboard_session_id is not None
                ):
                    dashboard_message = build_dashboard_message(
                        vehicle_id=vehicle_id,
                        vss_path=telemetry_vss_path,
                        payload=payload,
                        session_id=dashboard_session_id,
                    )
                    dashboard_session.put(
                        dashboard_key_expr,
                        json.dumps(dashboard_message, separators=(",", ":"))
                    )
                    print(
                        "[edge-service] dashboard published "
                        f"{telemetry_vss_path}={speed_kph} km/h"
                    )

                counter += 1
                time.sleep(interval)
        except KeyboardInterrupt:
            pass

    print("[edge-service] Stopped")


if __name__ == "__main__":
    main()
