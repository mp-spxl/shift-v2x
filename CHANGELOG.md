# Changelog


- `V2XClient` now always uses `v2cloud` as the `v2x_type` instead of reading it from the
  `V2X_TYPE` environment variable or constructor argument.
- Example services (`example/edge-service/main.py`, `example/cloud-service/main.py`,
  `example/docker-compose.yml`) migrated from raw Zenoh key expressions
  (e.g. `demo/edge/telemetry`, `ZENOH_FIRMWARE_KEYEXPR`) to VSS paths and the new
  convenience methods (e.g. `TELEMETRY_VSS_PATH=Vehicle/Powertrain/CombustionEngine/Speed`,
  `FIRMWARE_VSS_PATH=Vehicle/OTA/Firmware`); `EDGE_SERVICE_NAME`/`TELEMETRY_TOPIC` renamed to
  `EDGE_APP_NAME`/`TELEMETRY_VSS_PATH`.
- `mkdocs.yml` updated to include the new API spec page/assets.
