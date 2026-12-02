"""Unit tests for V2I/V2V adapter bridge logic."""

from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import threading
import time
import pytest
from types import SimpleNamespace

from adapters.bridge import BridgeConfig, VanetzaZenohBridge
from shift2sdv import V2XClient
import zenoh


class FakeSocket:
    def __init__(self) -> None:
        self.sent: list[tuple[bytes, tuple[str, int]]] = []

    def sendto(self, payload: bytes, dst: tuple[str, int]) -> None:
        self.sent.append((payload, dst))


def make_bridge() -> VanetzaZenohBridge:
    return VanetzaZenohBridge(
        BridgeConfig(
            adapter_name="v2v-adapter",
            v2x_type="v2v",
            vss_path="Vehicle/V2X/V2V/Message",
            listen_host="0.0.0.0",
            listen_port=5001,
            egress_host="127.0.0.1",
            egress_port=6001,
        )
    )


def test_bridge_builds_base64_envelope_for_udp_ingress() -> None:
    bridge = make_bridge()
    datagram = b"cam-payload"

    envelope = bridge._make_udp_to_zenoh_envelope(datagram, ("192.0.2.10", 12345))

    assert envelope["adapter"] == "v2v-adapter"
    assert envelope["v2x_type"] == "v2v"
    assert envelope["direction"] == "vanetza_to_zenoh"
    assert envelope["src"] == "192.0.2.10:12345"
    assert base64.b64decode(envelope["payload_b64"].encode("ascii")) == datagram


def test_bridge_ignores_loopback_from_same_bridge_id() -> None:
    bridge = make_bridge()
    socket = FakeSocket()
    bridge._udp_socket = socket

    sample = SimpleNamespace(
        key_expr="vehicles/car/v2v/event/Vehicle/V2X/V2V/Message",
        payload={
            "bridge_id": bridge.bridge_id,
            "payload_b64": base64.b64encode(b"ignored").decode("ascii"),
        },
    )

    bridge._on_zenoh_sample(sample)

    assert socket.sent == []


def test_bridge_forwards_external_zenoh_payload_to_udp() -> None:
    bridge = make_bridge()
    socket = FakeSocket()
    bridge._udp_socket = socket

    sample = SimpleNamespace(
        key_expr="vehicles/car/v2v/event/Vehicle/V2X/V2V/Message",
        payload={
            "bridge_id": "remote-bridge",
            "payload_b64": base64.b64encode(b"forward-me").decode("ascii"),
        },
    )

    bridge._on_zenoh_sample(sample)

    assert socket.sent == [(b"forward-me", ("127.0.0.1", 6001))]


@pytest.mark.parametrize("payload", [{"payload_b64": "not base64!"}, {"payload_b64": "é"}, {}, "invalid"])
def test_bridge_rejects_malformed_payload(payload) -> None:
    bridge = make_bridge()
    udp_socket = FakeSocket()
    bridge._udp_socket = udp_socket
    bridge._on_zenoh_sample(SimpleNamespace(key_expr="command", payload=payload))
    assert udp_socket.sent == []


@pytest.mark.parametrize("options", [{"listen_port": 0}, {"egress_port": 65536}, {"poll_interval_sec": 0}, {"multicast_group": "127.0.0.1"}])
def test_invalid_bridge_config(options):
    values = dict(adapter_name="v2v", v2x_type="v2v", vss_path="Vehicle/V2X/V2V/Message", listen_host="0.0.0.0", listen_port=5001, egress_host="127.0.0.1", egress_port=6001)
    values.update(options)
    with pytest.raises(ValueError):
        BridgeConfig(**values)


@pytest.mark.parametrize("v2x_type", ["v2v", "v2i"])
def test_real_zenoh_udp_roundtrip(tmp_path, monkeypatch, v2x_type):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        router_port = probe.getsockname()[1]
    router_config = zenoh.Config()
    router_config.insert_json5("mode", '"router"')
    router_config.insert_json5("listen/endpoints", json.dumps([f"tcp/127.0.0.1:{router_port}"]))
    router_config.insert_json5("scouting/multicast/enabled", "false")
    config_path = tmp_path / "client.json5"
    config_path.write_text(json.dumps({"mode": "client", "connect": {"endpoints": [f"tcp/127.0.0.1:{router_port}"]}, "scouting": {"multicast": {"enabled": False}}}))
    monkeypatch.setenv("ZENOH_CONFIG_URI", str(config_path))
    monkeypatch.setenv("VEHICLE_ID", "test-car")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as ingress, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as egress:
        ingress.bind(("127.0.0.1", 0))
        ingress_port = ingress.getsockname()[1]
        ingress.close()
        egress.bind(("127.0.0.1", 0))
        egress.settimeout(0.2)
        path = f"Vehicle/V2X/{v2x_type.upper()}/Message"
        bridge = VanetzaZenohBridge(BridgeConfig("test", v2x_type, path, "127.0.0.1", ingress_port, "127.0.0.1", egress.getsockname()[1]))
        received = []
        event = threading.Event()
        with zenoh.open(router_config), V2XClient(v2x_type=v2x_type) as client:
            def callback(sample):
                received.append(sample.payload)
                event.set()

            with client.subscribe_event(path, callback), client.publish_command(path) as command:
                worker = threading.Thread(target=bridge.run)
                worker.start()
                try:
                    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                        deadline = time.monotonic() + 5
                        while not event.is_set() and time.monotonic() < deadline:
                            sender.sendto(b"\x00\xffframe", ("127.0.0.1", ingress_port))
                            event.wait(0.1)
                    assert event.is_set(), "UDP frame was not published to Zenoh"
                    assert base64.b64decode(received[0]["payload_b64"]) == b"\x00\xffframe"
                    deadline = time.monotonic() + 5
                    while True:
                        command.put({"payload_b64": base64.b64encode(b"downlink").decode("ascii")})
                        try:
                            datagram, _ = egress.recvfrom(1024)
                            break
                        except socket.timeout:
                            assert time.monotonic() < deadline, "Zenoh command was not forwarded to UDP"
                    assert datagram == b"downlink"
                finally:
                    bridge.stop()
                    worker.join(timeout=3)
                    assert not worker.is_alive()


@pytest.mark.skipif(not os.environ.get("VANETZA_IMAGE"), reason="set VANETZA_IMAGE to run the Docker Vanetza integration test")
@pytest.mark.parametrize("v2x_type", ["v2v", "v2i"])
def test_vanetza_cam_roundtrip(tmp_path, monkeypatch, v2x_type):
    image = os.environ["VANETZA_IMAGE"]
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        router_port = probe.getsockname()[1]
    router_config = zenoh.Config()
    router_config.insert_json5("mode", '"router"')
    router_config.insert_json5("listen/endpoints", json.dumps([f"tcp/127.0.0.1:{router_port}"]))
    router_config.insert_json5("scouting/multicast/enabled", "false")
    config_path = tmp_path / "client.json5"
    config_path.write_text(json.dumps({"mode": "client", "connect": {"endpoints": [f"tcp/127.0.0.1:{router_port}"]}, "scouting": {"multicast": {"enabled": False}}}))
    monkeypatch.setenv("ZENOH_CONFIG_URI", str(config_path))
    monkeypatch.setenv("VEHICLE_ID", "vanetza-test")
    path = f"Vehicle/V2X/{v2x_type.upper()}/Message"
    bridge = VanetzaZenohBridge(BridgeConfig("vanetza-test", v2x_type, path, "0.0.0.0", 8947, "239.118.122.97", 8947, multicast_group="239.118.122.97", multicast_interface="127.0.0.1"))
    received = []
    event = threading.Event()
    containers = []
    with zenoh.open(router_config), V2XClient(v2x_type=v2x_type) as client:
        def callback(sample):
            received.append(base64.b64decode(sample.payload["payload_b64"]))
            event.set()

        with client.subscribe_event(path, callback), client.publish_command(path) as command:
            worker = threading.Thread(target=bridge.run)
            worker.start()
            try:
                sender = subprocess.check_output(["docker", "run", "-d", "--network", "host", image, "/home/socktap", "--link-layer", "udp", "--interface", "lo", "--security", "none", "--mac-address", "02:00:00:00:00:01", "--cam-interval", "300"], text=True).strip()
                containers.append(sender)
                assert event.wait(10), "No Vanetza frame reached Zenoh"
                frame = received[0]
                assert len(frame) > 14 and frame[12:14] == b"\x89\x47"
                subprocess.run(["docker", "rm", "-f", sender], check=True, stdout=subprocess.DEVNULL)
                containers.remove(sender)
                receiver = subprocess.check_output(["docker", "run", "-d", "--network", "host", image, "/home/socktap", "--link-layer", "udp", "--interface", "lo", "--security", "none", "--mac-address", "02:00:00:00:00:02", "--print-rx-cam"], text=True).strip()
                containers.append(receiver)
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    command.put({"payload_b64": base64.b64encode(frame).decode("ascii")})
                    event.wait(0.2)
                    logs = subprocess.check_output(["docker", "logs", receiver], stderr=subprocess.STDOUT, text=True)
                    if "Received CAM" in logs:
                        break
                    time.sleep(0.2)
                else:
                    pytest.fail(f"Vanetza did not receive the forwarded CAM: {logs}")
            finally:
                bridge.stop()
                worker.join(timeout=3)
                for container in containers:
                    subprocess.run(["docker", "rm", "-f", container], check=False, stdout=subprocess.DEVNULL)
                assert not worker.is_alive()
