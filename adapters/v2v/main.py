"""V2V adapter entrypoint.

Bridges Vanetza-style UDP datagrams with SHIFT V2V event topics through
shift2sdv.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adapters.bridge import build_arg_parser, run_from_args


def main() -> None:
    parser = build_arg_parser(
        default_v2x="v2v",
        default_adapter_name=os.environ.get("ADAPTER_NAME", "v2v-adapter"),
        default_vss_path=os.environ.get("V2V_VSS_PATH", "Vehicle/V2X/V2V/Message"),
    )

    parser.set_defaults(
        listen_host=os.environ.get("VANETZA_LISTEN_HOST", "0.0.0.0"),
        listen_port=int(os.environ.get("VANETZA_LISTEN_PORT", "5001")),
        egress_host=os.environ.get("VANETZA_EGRESS_HOST", "127.0.0.1"),
        egress_port=int(os.environ.get("VANETZA_EGRESS_PORT", "6001")),
        poll_interval_sec=float(os.environ.get("POLL_INTERVAL_SEC", "0.2")),
        max_datagram_size=int(os.environ.get("MAX_DATAGRAM_SIZE", "65535")),
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
    )

    args = parser.parse_args()
    run_from_args(args)


if __name__ == "__main__":
    main()
