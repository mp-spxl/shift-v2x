"""Unit tests for the public shift2sdv SDK wrappers."""

from types import SimpleNamespace

import pytest

from shift2sdv import Publisher, Queryable, Sample, Subscriber, V2XClient
from shift2sdv._session import build_config
from shift2sdv.topics import build_topic, validate_service_type, validate_v2x_type, validate_vss_path


class FakeResource:
    def __init__(self) -> None:
        self.undeclared = False

    def undeclare(self) -> None:
        self.undeclared = True


class FakeSession:
    def __init__(self) -> None:
        self.publisher = FakeResource()
        self.subscriber = FakeResource()
        self.queryable = FakeResource()
        self.closed = False

    def declare_publisher(self, key_expr: str) -> FakeResource:
        self.publisher.key_expr = key_expr
        self.publisher.put = lambda payload: setattr(self.publisher, "payload", payload)
        return self.publisher

    def declare_subscriber(self, key_expr: str, callback=None) -> FakeResource:
        self.subscriber.key_expr = key_expr
        self.subscriber.callback = callback
        self.subscriber.__iter__ = lambda: iter(())
        return self.subscriber

    def declare_queryable(self, key_expr: str, callback) -> FakeResource:
        self.queryable.key_expr = key_expr
        self.queryable.callback = callback
        return self.queryable

    def close(self) -> None:
        self.closed = True


def raw_sample(payload: str, key_expr: str = "vehicles/car/v2i/data"):
    return SimpleNamespace(
        payload=SimpleNamespace(to_string=lambda: payload),
        key_expr=key_expr,
        kind="PUT",
    )


def test_build_config_configures_client_without_multicast(monkeypatch):
    class FakeConfig:
        def __init__(self) -> None:
            self.values = []

        def insert_json5(self, key, value) -> None:
            self.values.append((key, value))

    monkeypatch.setattr("shift2sdv._session.zenoh.Config", FakeConfig)

    config = build_config("tcp/router:7447")

    assert config.values == [
        ("mode", '"client"'),
        ("connect/endpoints", '["tcp/router:7447"]'),
        ("scouting/multicast/enabled", "false"),
    ]
    with pytest.raises(ValueError, match="Unsupported Zenoh locator"):
        build_config("wss/router")


def test_sample_decodes_json_and_preserves_plain_text():
    decoded = Sample._from_zenoh(raw_sample('{"speed": 42}'))
    plain = Sample._from_zenoh(raw_sample("ready"))

    assert decoded.payload == {"speed": 42}
    assert decoded.raw == '{"speed": 42}'
    assert plain.payload == "ready"


@pytest.mark.parametrize(
    ("payload", "expected"),
    [({"speed": 42}, '{"speed": 42}'), (["a"], '["a"]'), (b"raw", "raw"), (7, "7")],
)
def test_publisher_serializes_supported_payloads(payload, expected):
    session = FakeSession()
    publisher = Publisher(session, "telemetry")

    publisher.put(payload)
    publisher.close()

    assert session.publisher.payload == expected
    assert session.publisher.undeclared


def test_subscriber_callback_decodes_messages_and_close_releases_resource():
    session = FakeSession()
    received = []
    subscriber = Subscriber(session, "telemetry", received.append)

    session.subscriber.callback(raw_sample('{"rpm": 1200}'))
    subscriber.close()

    assert received[0].payload == {"rpm": 1200}
    assert session.subscriber.undeclared


def test_subscriber_callback_mode_cannot_be_iterated():
    subscriber = Subscriber(FakeSession(), "telemetry", lambda sample: None)

    error = pytest.raises(RuntimeError, lambda: next(iter(subscriber)))
    assert "Cannot iterate" in str(error.value)


def test_queryable_serializes_response_and_returns_handler_errors():
    session = FakeSession()
    queryable = Queryable(session, "firmware", lambda key: {"key": key})
    query = SimpleNamespace(key_expr="firmware", reply=lambda key, payload: setattr(query, "reply_args", (key, payload)))

    session.queryable.callback(query)
    assert query.reply_args == ("firmware", '{"key": "firmware"}')

    failing = Queryable(session, "failing", lambda key: (_ for _ in ()).throw(ValueError("bad request")))
    failing_query = SimpleNamespace(key_expr="failing", reply=lambda key, payload: setattr(failing_query, "reply_args", (key, payload)))
    failing._on_query(failing_query)

    assert failing_query.reply_args == ("failing", '{"error": "bad request"}')


def test_client_open_factories_and_close(monkeypatch):
    session = FakeSession()
    loaded_paths = []

    class FakeConfig:
        @staticmethod
        def from_file(path):
            loaded_paths.append(path)
            return "config"

    monkeypatch.setattr("shift2sdv.client.zenoh.Config", FakeConfig)
    monkeypatch.setattr("shift2sdv.client.zenoh.init_log_from_env_or", lambda level: None)
    monkeypatch.setattr("shift2sdv.client.open_session_with_retry", lambda config: session)
    client = V2XClient("file:///tmp/zenoh.json5", "v2i", "car-7")

    assert client.open() is client
    assert loaded_paths == ["/tmp/zenoh.json5"]
    assert client.is_connected()
    assert client.publisher("telemetry")._key_expr == "vehicles/car-7/v2i/telemetry"
    assert client.subscriber("events")._key_expr == "vehicles/car-7/v2i/events"
    client.close()
    assert session.closed


def test_client_requires_valid_v2x_type(monkeypatch):
    monkeypatch.delenv("V2X_TYPE", raising=False)
    with pytest.raises(ValueError, match="invalid v2x_type"):
        V2XClient(v2x_type="bogus")
    with pytest.raises(ValueError, match="invalid v2x_type"):
        V2XClient()


def test_client_v2x_type_from_environment(monkeypatch):
    monkeypatch.setenv("V2X_TYPE", "v2v")
    client = V2XClient(vehicle_id="car-7")
    assert client._full_key("event") == "vehicles/car-7/v2v/event"


def test_client_requires_configuration_and_open_session():
    client = V2XClient(v2x_type="v2i")

    with pytest.raises(ValueError, match="ZENOH_CONFIG_URI not provided"):
        client.open()
    with pytest.raises(RuntimeError, match="not connected"):
        client.publisher("telemetry")


# ----------------------------------------------------------------------
# topics.py validators
# ----------------------------------------------------------------------


def test_validate_v2x_type_accepts_known_values_and_rejects_others():
    assert validate_v2x_type("v2v") == "v2v"
    with pytest.raises(ValueError, match="invalid v2x_type"):
        validate_v2x_type("v2x")


def test_validate_service_type_accepts_known_values_and_rejects_others():
    assert validate_service_type("telemetry") == "telemetry"
    with pytest.raises(ValueError, match="invalid service_type"):
        validate_service_type("unknown")


def test_validate_vss_path_accepts_pascal_case_and_rejects_others():
    assert validate_vss_path("Vehicle/Chassis/SteeringWheel/Angle") == "Vehicle/Chassis/SteeringWheel/Angle"
    with pytest.raises(ValueError, match="invalid VSS sub-path"):
        validate_vss_path("vehicle/chassis")
    with pytest.raises(ValueError, match="invalid VSS sub-path"):
        validate_vss_path("Vehicle/steering_angle")


def test_build_topic_assembles_validated_segments():
    topic = build_topic("car-7", "v2i", "telemetry", "Vehicle/Speed")
    assert topic == "vehicles/car-7/v2i/telemetry/Vehicle/Speed"
    with pytest.raises(ValueError):
        build_topic("car-7", "bogus", "telemetry", "Vehicle/Speed")


# ----------------------------------------------------------------------
# V2XClient per-service-type convenience methods
# ----------------------------------------------------------------------


@pytest.fixture
def connected_client(monkeypatch):
    session = FakeSession()
    client = V2XClient(v2x_type="v2i", vehicle_id="car-7")
    monkeypatch.setattr(client, "_require_session", lambda: session)
    monkeypatch.setattr(client, "_session", session)
    return client, session


@pytest.mark.parametrize(
    ("publish_method", "subscribe_method", "service_type"),
    [
        ("publish_telemetry", "subscribe_telemetry", "telemetry"),
        ("publish_command", "subscribe_command", "command"),
        ("publish_alert", "subscribe_alert", "alert"),
        ("publish_event", "subscribe_event", "event"),
    ],
)
def test_service_type_convenience_methods_build_expected_topic(
    connected_client, publish_method, subscribe_method, service_type
):
    client, session = connected_client
    expected = f"vehicles/car-7/v2i/{service_type}/Vehicle/Speed"

    pub = getattr(client, publish_method)("Vehicle/Speed")
    assert pub._key_expr == expected

    sub = getattr(client, subscribe_method)("Vehicle/Speed")
    assert sub._key_expr == expected


def test_serve_query_builds_expected_topic(connected_client):
    client, session = connected_client
    qbl = client.serve_query("Vehicle/Speed", lambda key: {})
    assert qbl._key_expr == "vehicles/car-7/v2i/query/Vehicle/Speed"


def test_query_builds_expected_topic_and_delegates_to_query_data(connected_client, monkeypatch):
    client, session = connected_client
    seen = {}

    def fake_query_data(key_expr, timeout_sec=5.0):
        seen["key_expr"] = key_expr
        seen["timeout_sec"] = timeout_sec
        return {"ok": True}

    monkeypatch.setattr(client, "query_data", fake_query_data)

    result = client.query("Vehicle/Speed", timeout_sec=2.0)

    assert result == {"ok": True}
    assert seen == {"key_expr": "vehicles/car-7/v2i/query/Vehicle/Speed", "timeout_sec": 2.0}