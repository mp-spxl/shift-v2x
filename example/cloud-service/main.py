import os
import signal

from shift2sdv import ShiftClient, Sample


def main() -> None:
    keyexpr = os.environ.get("ZENOH_KEYEXPR", "demo/edge/**")

    stop = False

    def handle_signal(_signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    with ShiftClient() as client:
        print(f"[cloud-service] Subscribing to '{keyexpr}'")
        with client.subscriber(keyexpr) as sub:
            for sample in sub:
                print(
                    f"[cloud-service] recv kind={sample.kind} key={sample.key_expr} payload={sample.payload}"
                )
                if stop:
                    break

    print("[cloud-service] Stopped")


if __name__ == "__main__":
    main()
