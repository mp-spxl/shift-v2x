"""Reusable UDP <-> Zenoh bridge for V2X adapters.

This module bridges raw UDP datagrams (Vanetza-compatible I/O) and SHIFT
service topics through the shift2sdv SDK.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import ipaddress
import logging
import os
import signal
import socket
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from shift2sdv import Sample, V2XClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BridgeConfig:
    """Configuration for a single adapter bridge instance."""

    adapter_name: str
    v2x_type: str
    vss_path: str
    listen_host: str
    listen_port: int
    egress_host: str
    egress_port: int
    poll_interval_sec: float = 0.2
    max_datagram_size: int = 65535
    multicast_group: Optional[str] = None
    multicast_interface: str = "0.0.0.0"

    def __post_init__(self) -> None:
        if not (1 <= self.listen_port <= 65535 and 1 <= self.egress_port <= 65535):
            raise ValueError("UDP ports must be between 1 and 65535")
        if self.poll_interval_sec <= 0 or not 1 <= self.max_datagram_size <= 65535:
            raise ValueError("Invalid poll interval or maximum datagram size")
        if self.multicast_group and not ipaddress.IPv4Address(self.multicast_group).is_multicast:
            raise ValueError("multicast_group must be an IPv4 multicast address")
        ipaddress.IPv4Address(self.multicast_interface)


class VanetzaZenohBridge:
    """Bridge UDP datagrams to Zenoh event messages and back."""

    def __init__(self, config: BridgeConfig) -> None:
        self._config = config
        self._bridge_id = f"{config.adapter_name}-{uuid.uuid4().hex[:8]}"
        self._stop_event = threading.Event()
        self._socket_lock = threading.Lock()
        self._udp_socket: Optional[socket.socket] = None
        self._sender_port: Optional[int] = None

    @property
    def bridge_id(self) -> str:
        return self._bridge_id

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        """Start the bridge loop until stopped by signal or KeyboardInterrupt."""
        cfg = self._config
        logger.info(
            "starting %s bridge_id=%s v2x_type=%s topic=%s",
            cfg.adapter_name,
            self._bridge_id,
            cfg.v2x_type,
            cfg.vss_path,
        )
        logger.info(
            "udp ingress=%s:%s egress=%s:%s",
            cfg.listen_host,
            cfg.listen_port,
            cfg.egress_host,
            cfg.egress_port,
        )

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver, \
             socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            if cfg.multicast_group:
                receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                membership = socket.inet_aton(cfg.multicast_group) + socket.inet_aton(cfg.multicast_interface)
                receiver.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)
                sender.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(cfg.multicast_interface))
            receiver.bind((cfg.listen_host, cfg.listen_port))
            receiver.settimeout(cfg.poll_interval_sec)
            sender.bind((cfg.multicast_interface, 0))
            self._sender_port = sender.getsockname()[1]
            self._udp_socket = sender
            try:
                with V2XClient(v2x_type=cfg.v2x_type) as client, client.publish_event(
                    cfg.vss_path
                ) as publisher, client.subscribe_command(
                    cfg.vss_path, on_sample=self._on_zenoh_sample
                ):
                    self._run_ingress_loop(publisher, receiver)
            finally:
                self._udp_socket = None
                self._sender_port = None

        logger.info("%s bridge stopped", cfg.adapter_name)

    def _run_ingress_loop(self, publisher: Any, udp_socket: socket.socket) -> None:
        cfg = self._config
        while not self._stop_event.is_set():
            try:
                datagram, src = udp_socket.recvfrom(cfg.max_datagram_size)
            except socket.timeout:
                continue
            except OSError as exc:
                if self._stop_event.is_set():
                    break
                logger.warning("udp recv failed: %s", exc)
                continue

            if cfg.multicast_group and src[1] == self._sender_port:
                continue
            envelope = self._make_udp_to_zenoh_envelope(datagram, src)
            publisher.put(envelope)
            logger.debug(
                "forwarded udp->zenoh src=%s bytes=%s",
                f"{src[0]}:{src[1]}",
                len(datagram),
            )

    def _on_zenoh_sample(self, sample: Sample) -> None:
        payload = sample.payload
        if not isinstance(payload, dict):
            logger.debug("ignored non-object payload on %s", sample.key_expr)
            return

        if payload.get("bridge_id") == self._bridge_id:
            logger.debug("ignored loopback message on %s", sample.key_expr)
            return

        payload_b64 = payload.get("payload_b64")
        if not isinstance(payload_b64, str):
            logger.debug("ignored payload without payload_b64 field")
            return

        try:
            datagram = base64.b64decode(payload_b64.encode("ascii"), validate=True)
        except (ValueError, binascii.Error) as exc:
            logger.warning("invalid payload_b64 in zenoh sample: %s", exc)
            return

        udp_socket = self._udp_socket
        if udp_socket is None:
            logger.debug("udp socket not ready, dropping zenoh sample")
            return

        cfg = self._config
        try:
            with self._socket_lock:
                udp_socket.sendto(datagram, (cfg.egress_host, cfg.egress_port))
            logger.debug(
                "forwarded zenoh->udp dst=%s:%s bytes=%s",
                cfg.egress_host,
                cfg.egress_port,
                len(datagram),
            )
        except OSError as exc:
            logger.warning("failed to forward zenoh sample to udp: %s", exc)

    def _make_udp_to_zenoh_envelope(self, datagram: bytes, src: tuple[str, int]) -> dict[str, Any]:
        return {
            "bridge_id": self._bridge_id,
            "adapter": self._config.adapter_name,
            "v2x_type": self._config.v2x_type,
            "direction": "vanetza_to_zenoh",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "src": f"{src[0]}:{src[1]}",
            "payload_b64": base64.b64encode(datagram).decode("ascii"),
        }

def build_arg_parser(default_v2x: str, default_adapter_name: str, default_vss_path: str) -> argparse.ArgumentParser:
    """Build a CLI parser shared by V2V and V2I adapter entrypoints."""
    parser = argparse.ArgumentParser(description=f"{default_adapter_name} UDP<->Zenoh bridge")
    parser.add_argument("--adapter-name", default=default_adapter_name)
    parser.add_argument("--v2x-type", default=default_v2x, choices=[default_v2x])
    parser.add_argument("--vss-path", default=default_vss_path)
    parser.add_argument("--listen-host", default="0.0.0.0")
    parser.add_argument("--listen-port", type=int)
    parser.add_argument("--egress-host", default="127.0.0.1")
    parser.add_argument("--egress-port", type=int)
    parser.add_argument("--poll-interval-sec", type=float, default=0.2)
    parser.add_argument("--max-datagram-size", type=int, default=65535)
    parser.add_argument("--multicast-group", default=os.environ.get("VANETZA_MULTICAST_GROUP"))
    parser.add_argument("--multicast-interface", default=os.environ.get("VANETZA_MULTICAST_INTERFACE", "0.0.0.0"))
    parser.add_argument("--log-level", default="INFO")
    return parser


def run_from_args(args: argparse.Namespace) -> None:
    if args.listen_port is None or args.egress_port is None:
        raise ValueError("Both listen_port and egress_port must be provided")
    if not os.environ.get("VEHICLE_ID"):
        raise ValueError("VEHICLE_ID must be set")

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    bridge = VanetzaZenohBridge(
        BridgeConfig(
            adapter_name=args.adapter_name,
            v2x_type=args.v2x_type,
            vss_path=args.vss_path,
            listen_host=args.listen_host,
            listen_port=args.listen_port,
            egress_host=args.egress_host,
            egress_port=args.egress_port,
            poll_interval_sec=args.poll_interval_sec,
            max_datagram_size=args.max_datagram_size,
            multicast_group=args.multicast_group,
            multicast_interface=args.multicast_interface,
        )
    )

    def handle_signal(_signum: int, _frame: Any) -> None:
        bridge.stop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, handle_signal)
    bridge.run()
