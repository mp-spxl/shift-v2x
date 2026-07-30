# Kubernetes Deployment

This guide explains how to deploy SHIFT2SDV services to Kubernetes using Helm.
This guide shows how to deploy the cloud environment, in particular the cloud router and cloud service, but the concept can also be applied to the edge stack.

## Prerequisites

- **Kubernetes cluster** — v1.20+
- **Helm** — v3.0+
- **kubectl** — configured to access your cluster
- **Docker registry** — For container images (optional, can use public images)

## Helm Chart Structure

The repository includes Helm charts for deploying services:

```
k8s/
├── cloud-router/              # Cloud Zenoh router Helm chart
│   ├── Chart.yaml
│   ├── values.yaml
│   ├── templates/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   ├── configmap.yaml
│   │   └── ...
│   └── README.md
│
└── cloud-service/             # Cloud service deployment
    ├── deployment.yaml
    ├── configmap.yaml
    ├── kustomization.yaml
    └── README.md
```

## Deployment Steps

### 1. Create Namespace

```bash
kubectl create namespace shift-v2x
```

### 2. Build and Push Images

Build service images and push to your registry:

```bash
# Build edge service image
docker build -t registry.example.com/shift/edge-service:1.0 .

# Push to registry
docker push registry.example.com/shift/edge-service:1.0
```

### 3. Deploy Zenoh Router (Helm)

Deploy the cloud Zenoh router using the Helm chart:

```bash
helm install cloud-router k8s/cloud-router/ \
  --namespace shift-v2x \
  --values k8s/cloud-router/values.yaml
```

### 4. Deploy cloud services (kubectl)

Make sure to edit the `deployment.yml` file and set the correct docker image url.
Deploy services using kubectl:

```bash
# Cloud service
kubectl apply -k k8s/cloud-service/ -n shift-v2x


## Monitoring and Logs

### View Pod Logs

```bash
# Real-time logs
kubectl logs -f deployment/edge-service -n shift-v2x

# Last 100 lines
kubectl logs --tail=100 deployment/edge-service -n shift-v2x
```

### Get Pod Status

```bash
kubectl get pods -n shift-v2x
kubectl describe pod <pod-name> -n shift-v2x
```

### Check Service Status

```bash
kubectl get svc -n shift-v2x
kubectl describe svc cloud-router-service -n shift-v2x
```

## Helm Values Customization

Customize deployment with Helm values:

```yaml
# values.yaml
# Number of cloud-router pod replicas.
# The Zenoh router is stateful; use 1 unless you have a specific HA setup.
replicaCount: 1

# Container image for the Zenoh router.
image:
  repository: eclipse/zenoh
  tag: latest
  pullPolicy: IfNotPresent

# Override the chart name used in resource names.
# Leave empty to use the chart name.
nameOverride: ""
fullnameOverride: ""

# ServiceAccount settings.
serviceAccount:
  # Create a dedicated ServiceAccount for the router pod.
  create: true
  automount: true
  # Annotations to add to the ServiceAccount (e.g. for IRSA, Workload Identity).
  annotations: {}
  # Use an existing ServiceAccount name instead of the auto-generated one.
  name: ""

# Additional annotations and labels added to the router pod.
podAnnotations: {}
podLabels: {}

# Pod-level security context (e.g. runAsUser, fsGroup).
podSecurityContext: {}

# Container-level security context (e.g. readOnlyRootFilesystem, capabilities).
securityContext: {}

# Kubernetes Service configuration for the router.
service:
  # NodePort exposes the router outside the cluster; use ClusterIP for internal-only access.
  type: NodePort
  # Service port exposed on the ClusterIP (Zenoh TLS port).
  port: 7448
  # Container port the Zenoh router listens on.
  targetPort: 7448
  # Static NodePort number (only used when type is NodePort).
  # Must be in the range 30000–32767.
  nodePort: 31699
  protocol: TCP

# TLS configuration for the Zenoh router.
tls:
  # Enable mTLS between edge and cloud routers.
  # When enabled, the router mounts the secret at /etc/zenoh/tls.
  enabled: true
  # Name of the Kubernetes Secret containing tls.crt, tls.key, and ca.crt.
  # Generate the secret with: kubectl apply -f config/tls/k8s-tls-secret.yaml
  secretName: "cloud-router-tls-secret"

# Ingress configuration for exposing the router via an Ingress controller.
ingress:
  enabled: false
  className: ""
  annotations: {}
  host: ""
  tls:
    enabled: false
    secretName: ""

# Zenoh router configuration passed to the config.json5 ConfigMap.
router:
  # Zenoh operating mode. Must be "router" for a routing node.
  mode: router
  # Endpoints the router listens on.
  # Use tls/... for encrypted connections, tcp/... for unencrypted.
  listenEndpoints:
    - tls/0.0.0.0:7448  # mTLS endpoint (used by edge routers)
    - tcp/0.0.0.0:7449  # Plain TCP endpoint (used for internal cluster traffic)
  # Remote router endpoints to connect to (leave empty for a standalone cloud router).
  connectEndpoints: []

# CPU and memory resource requests and limits for the router container.
# Example:
#   limits:
#     cpu: 500m
#     memory: 256Mi
#   requests:
#     cpu: 100m
#     memory: 128Mi
resources: {}

# Extra environment variables injected into the router container.
env:
 - name: RUST_LOG
   value: "debug"  # Set to "info" or "warn" in production

# Extra envFrom sources (ConfigMaps, Secrets) injected into the router container.
envFrom: []

# Node selector to constrain which nodes the router pod can be scheduled on.
nodeSelector: {}

# Tolerations allow the pod to be scheduled on tainted nodes.
tolerations: []

# Affinity rules for advanced pod scheduling (e.g. anti-affinity for HA).
affinity: {}

```

## Exposing the Zenoh Router

Zenoh communication over TCP/UDP requires Layer 4 (transport-layer) routing to the Zenoh Router service.

By default, the Helm chart exposes the router endpoint by creating a Kubernetes NodePort Service, which binds a port on each cluster node and forwards incoming TCP/UDP traffic to the corresponding port of the Zenoh Router Service within the cluster.