# Troubleshooting

## Cloud Service Receives Nothing

Checks:

- Confirm `edge-router` is running and listening on `7447`.
- Confirm `cloud-router` is running and listening on `7448`.
- Confirm edge router config includes `connect.endpoints: ["tcp/cloud-router:7448"]`.
- Confirm publisher key expression matches subscriber pattern.

Commands:

```bash
docker compose logs edge-router --tail=200
docker compose logs cloud-router --tail=200
docker compose logs edge-service --tail=200
docker compose logs cloud-service --tail=200
```

## Port Already In Use

This repository already remaps host ports to avoid common collisions:

- host `17447` -> container `7447` (edge router)
- host `17448` -> container `7448` (cloud router)

If these are also occupied on your machine, update host bindings in `docker-compose.yml`.

## Wrong Locator In A Custom Client

Use service DNS names when connecting from inside Docker (`edge-router`, `cloud-router`).
Use `localhost` when running client on host and binding router ports.

## Subscription Pattern Mismatch

- Exact stream: `demo/edge/telemetry`
- Wildcard subtree: `demo/edge/**`

If you publish on one key and subscribe on an unrelated key, no sample will be delivered.
