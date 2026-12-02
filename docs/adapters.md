# V2V and V2I adapters

The adapters connect a local UDP endpoint to the edge Zenoh router using
`shift2sdv`. They forward opaque binary datagrams: they do not decode ETSI
messages, verify signatures, enforce geofencing, or translate to VSS signals.
The default paths below are project-specific topic names, not standardized VSS
signals. V2V and V2I are isolated by their Zenoh channel; their transport is
otherwise identical.

## Topics

For `VEHICLE_ID=car-7`, the V2V adapter uses:

- `vehicles/car-7/v2v/event/Vehicle/V2X/V2V/Message`: received UDP datagrams.
- `vehicles/car-7/v2v/command/Vehicle/V2X/V2V/Message`: datagrams to send.

The V2I adapter uses `v2i` and `Vehicle/V2X/V2I/Message` instead. Incoming
events are JSON objects containing `payload_b64`, `bridge_id`, `adapter`,
`v2x_type`, `direction`, `timestamp`, and UDP `src`. To transmit, publish a
JSON object with `payload_b64` containing the base64-encoded complete datagram
on the command topic. These separate topics prevent Zenoh event messages from
being automatically retransmitted. UDP datagrams are not reliable or ordered.

## Run

Install the SDK and configure a Zenoh client connection to the edge router:

```bash
python -m pip install -e libs
export ZENOH_CONFIG_URI=/absolute/path/to/zenoh-client.json5
export VEHICLE_ID=car-7
python -m adapters.v2v.main
```

Run the V2I adapter with `python -m adapters.v2i.main`. By default, V2V listens
on UDP `0.0.0.0:5001` and transmits to `127.0.0.1:6001`; V2I uses ports `5002`
and `6002`. Override these with `VANETZA_LISTEN_HOST`, `VANETZA_LISTEN_PORT`,
`VANETZA_EGRESS_HOST` and `VANETZA_EGRESS_PORT`, or the corresponding CLI
options. `V2V_VSS_PATH` and `V2I_VSS_PATH` change the topic suffix. Run either
module with `--help` for all options. `VEHICLE_ID` and `ZENOH_CONFIG_URI` are
required. Applications using the SDK must set `V2X_TYPE` or pass `v2x_type`.

For example, transmit a complete frame from an application:

```python
import base64
from shift2sdv import V2XClient

frame = bytes.fromhex("ffffffffffff0200000000018947")  # Example header only, not a valid ITS packet
with V2XClient(v2x_type="v2v") as client:
    with client.publish_command("Vehicle/V2X/V2V/Message") as publisher:
        publisher.put({"payload_b64": base64.b64encode(frame).decode("ascii")})
```

## Vanetza UDP link

Vanetza `socktap --link-layer udp` exchanges complete Ethernet frames over
multicast `239.118.122.97:8947`, including the Ethernet header and GeoNetworking
payload. Configure the adapter to join that group and send to it:

```bash
export VANETZA_LISTEN_HOST=0.0.0.0
export VANETZA_LISTEN_PORT=8947
export VANETZA_EGRESS_HOST=239.118.122.97
export VANETZA_EGRESS_PORT=8947
export VANETZA_MULTICAST_GROUP=239.118.122.97
export VANETZA_MULTICAST_INTERFACE=127.0.0.1
python -m adapters.v2v.main
```

Set the interface address to the address of the interface used by Vanetza;
`127.0.0.1` is for a same-host loopback test. Use different network namespaces
or interfaces to represent distinct vehicle or roadside networks. A single
shared multicast group is a shared medium, not separate V2V/V2I networks.
The adapter ignores multicast datagrams from its own sending port to avoid
re-publishing its transmissions; a sender on another host that happens to use
that same UDP source port will also be ignored. The interface must support
multicast. A real radio interface or middleware with a different wire format
requires its own integration; UDP multicast is a test transport, not an ITS-G5
or C-V2X radio implementation.

## Tests

```bash
python -m pip install -e libs pytest
python -m pytest libs/tests -q
```

The normal suite starts a local Zenoh router and tests both UDP directions. To
also test actual CAM frames with two Vanetza `socktap` processes, use Linux,
Docker with host networking, and an image containing `/home/socktap`:

```bash
docker pull salva25/vanetza_bin:latest
VANETZA_IMAGE=salva25/vanetza_bin:latest python -m pytest libs/tests/test_adapters.py -q
```

This third-party image is not maintained by this project. The integration test
uses the fixed multicast group and port on loopback; do not run it concurrently
with other users of that group. It disables Vanetza security for testing.

UDP is unauthenticated, and a Zenoh command can cause arbitrary datagrams to be
sent to the configured endpoint. Restrict UDP network access and apply Zenoh
authentication and ACLs to command topics before deploying. Production V2X
requires appropriate message validation, ITS security, and radio integration.