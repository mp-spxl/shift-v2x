# Cloud Service on Kubernetes

This folder contains Kubernetes manifests for running the cloud service worker.

## Prerequisites

Build and publish the image from the repository root, then update `deployment.yaml` image if needed.

## Deploy

```bash
kubectl apply -k example/cloud-service/k8s
```

## Verify

```bash
kubectl get pods -l app.kubernetes.io/name=cloud-service
kubectl logs -l app.kubernetes.io/name=cloud-service --tail=100
```

## Configuration

Edit `configmap.yaml` to set:

- `ZENOH_CONNECT` (for example `tcp/cloud-router:7448`)
- `ZENOH_KEYEXPR`
- `ZENOH_FIRMWARE_KEYEXPR`
