# Access Control

This guide explains how to configure Zenoh access control on the edge and cloud routers, and how to allow a new service.

## Overview

Every client logs in with a username and password. The router then allows only the operations listed for that username. Anything else is denied, even if the login succeeds.

Passwords live in `credentials.txt`. Who may publish or subscribe, and on which keys, lives in the router `json5`. The same files also enable mutual TLS: the certificate authenticates the connection, and the access-control rules decide what that identity may do.

## Credentials

Copy the template and replace the passwords:

```bash
cp config/acl/credentials.txt.example config/acl/credentials.txt
```

One identity per line, `username:password`:

```
router_edge:change-me-router-edge
router_cloud:change-me-router-cloud
vss_bridge:change-me-vss-bridge
store_forward:change-me-store-forward
ingestor:change-me-ingestor
```

The username is the service name. `router_edge` and `router_cloud` must use the same password here and in the router file. Do not commit `credentials.txt`.

The routers and the services read this file from `/etc/zenoh/credentials.txt`.

## Router configuration

Copy the templates if the router files are not present yet:

```bash
cp config/acl/edge-router.json5.example config/acl/edge-router.json5
cp config/acl/cloud-router.json5.example config/acl/cloud-router.json5
```

Each router names itself and points at the password file:

```json5
transport: {
  auth: {
    usrpwd: {
      user: "router_edge",
      password: "change-me-router-edge",
      dictionary_file: "/etc/zenoh/credentials.txt",
    },
  },
},
```

On the cloud router the user is `router_cloud` with its own password.

Access control is three lists. A **rule** is one allowed operation. A **subject** is a username. A **policy** attaches rules to subjects.

```json5
access_control: {
  enabled: true,
  default_permission: "deny",
  rules: [
    {
      id: "vss-raw-pub",
      permission: "allow",
      flows: ["ingress"],
      messages: ["put", "delete"],
      key_exprs: ["shift2sdv/edge/vss/raw", "shift2sdv/edge/vss/raw/**"],
    },
  ],
  subjects: [
    { id: "vss_bridge", usernames: ["vss_bridge"] },
  ],
  policies: [
    { subjects: ["vss_bridge"], rules: ["vss-raw-pub"] },
  ],
},
```

`ingress` is the client sending to the router. `egress` is the router delivering to the client. Publishing is an ingress `put`. Subscribing needs an ingress `declare_subscriber` and an egress `put` on the same keys, otherwise the samples are never delivered. Write both the exact key and the `/**` form.

The link allows TLS only (`protocols: ["tls"]`, `enable_mtls: true`). Peer routers are also matched by certificate common name:

```json5
{ id: "router_cloud", usernames: ["router_cloud"] },
{ id: "router_cloud_tls", cert_common_names: ["zenoh.local", "zenoh.shift.spindoxlabs.it"] },
```

Give both subjects the same rules. On the cloud router the peer is `router_edge`, with common name `zenoh.local`.

### Edge router

| Username | Allowed |
|---|---|
| `vss_bridge` | publish `shift2sdv/edge/vss/raw/**` |
| `store_forward` | subscribe to raw VSS, publish `vehicles/{vehicleId}/{v2xType}/telemetry/{vssPath}`, liveliness |
| `router_cloud` | carry `vehicles/{vehicleId}/{v2xType}/telemetry/{vssPath}` and liveliness across the link |

### Cloud router

| Username | Allowed |
|---|---|
| `router_edge` | bring in `vehicles/{vehicleId}/{v2xType}/telemetry/{vssPath}` and liveliness |
| `ingestor` | subscribe to that stream and receive it |
| `store_forward` | publish `vehicles/{vehicleId}/{v2xType}/telemetry/{vssPath}` when it connects here instead of the edge |

## Add a service

1. Add `username:password` to `credentials.txt`.
2. On the router that service connects to, add a rule for its keys, a subject with that username, and a policy that links them.
3. If the data must cross to the other router, allow the peer subject to carry that key, and allow the subscriber on the far side to receive it.
4. Restart the router that you edited. The file is not reloaded automatically.

```bash
docker compose -f services/docker-compose.cloud.yml restart zenoh_router
docker compose -f services/docker-compose.edge.yml restart zenoh_router_edge
```

A service that only subscribes uses `declare_subscriber` on ingress and `put` on egress. A service that only publishes uses `put` on ingress.
