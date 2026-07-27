# zenoh-router Helm Chart

Deploy an Eclipse Zenoh router on Kubernetes.

## Install

```bash
helm install cloud-router ./k8s/cloud-router
```

## Upgrade

```bash
helm upgrade cloud-router ./k8s/cloud-router
```

## Uninstall

```bash
helm uninstall cloud-router
```

## Common overrides

Service is exposed as `LoadBalancer` by default on port `443` and forwards to router port `7448`.

Expose on a different service type if needed:

```bash
helm install cloud-router ./k8s/cloud-router \
  --set service.type=NodePort
```

Set listen/connect endpoints:

```bash
helm install edge-router ./k8s/cloud-router \
  --set router.listenEndpoints[0]=tcp/0.0.0.0:7447 \
  --set router.connectEndpoints[0]=tcp/cloud-router:7448
```

Use a values file:

```bash
helm install cloud-router ./k8s/cloud-router -f my-values.yaml
```

Set environment variables:

```yaml
env:
  - name: RUST_LOG
    value: info
  - name: ZENOH_ROUTER_NAME
    value: cloud-router

envFrom:
  - configMapRef:
      name: zenoh-router-env
  - secretRef:
      name: zenoh-router-secrets
```

Or via CLI:

```bash
helm upgrade --install cloud-router ./k8s/cloud-router \
  --set env[0].name=RUST_LOG \
  --set env[0].value=debug
```

Note: Zenoh router traffic is raw TCP. Point your DNS record to the Service `LoadBalancer` address.
