# Kubernetes Deployment

This guide explains how to deploy SHIFT2SDV services to Kubernetes using Helm.
This involves the cloud environment, but it can be also applied to edge services.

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

### 4. Deploy Services (kubectl)

Deploy services using kubectl:

```bash
# Cloud service
kubectl apply -f k8s/cloud-service/ -n shift-v2x

# Edge service (adjust as needed for your environment)
kubectl apply -f k8s/edge-service/ -n shift-v2x
```

## Configuration Management

### ConfigMap for YAML Config

Create ConfigMaps from YAML configuration files:

```bash
kubectl create configmap edge-service-config \
  --from-file=example/edge-service/config.yaml \
  -n shift-v2x
```

### Update ConfigMap

```bash
kubectl create configmap edge-service-config \
  --from-file=example/edge-service/config.yaml \
  -n shift-v2x \
  --dry-run=client -o yaml | kubectl apply -f -
```

### Mount ConfigMap in Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: edge-service
spec:
  template:
    spec:
      containers:
      - name: edge-service
        image: <service image url>
        volumeMounts:
        - name: config
          mountPath: /app/config.yaml
          subPath: config.yaml
      volumes:
      - name: config
        configMap:
          name: edge-service-config
```

## Environment Variables

Set Zenoh connection parameters via environment variables:

```yaml
apiVersion: v1
kind: Deployment
metadata:
  name: edge-service
spec:
  template:
    spec:
      containers:
      - name: edge-service
        env:
        - name: ZENOH_CONNECT
          value: "tcp/cloud-router-service:7448"
        - name: V2X_CONFIG
          value: "/app/config.yaml"
        - name: ZENOH_CONNECT_RETRIES
          value: "100"
        - name: ZENOH_CONNECT_RETRY_DELAY_SEC
          value: "2.0"
```

## Service Discovery

### Create Kubernetes Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: cloud-router-service
  namespace: shift-v2x
spec:
  type: ClusterIP
  selector:
    app: cloud-router
  ports:
  - name: zenoh
    port: 7448
    targetPort: 7448
```

### DNS Resolution

Services can connect using Kubernetes DNS:

```bash
tcp/cloud-router-service.shift-v2x.svc.cluster.local:7448
```

Or within the same namespace:

```bash
tcp/cloud-router-service:7448
```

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
# custom-values.yaml
image:
  repository: eclipse/zenoh:latest
  tag: 1.0
  pullPolicy: IfNotPresent

replicaCount: 2

resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 250m
    memory: 256Mi

affinity:
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution:
    - weight: 100
      podAffinityTerm:
        labelSelector:
          matchExpressions:
          - key: app
            operator: In
            values:
            - cloud-router
        topologyKey: kubernetes.io/hostname
```

Install with custom values:

```bash
helm install cloud-router k8s/cloud-router/ \
  --namespace shift-v2x \
  --values custom-values.yaml
```

## Ingress and Load Balancing

### Expose Zenoh Router

For edge-to-cloud communication across clusters, use a LoadBalancer service:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: cloud-router-lb
  namespace: shift-v2x
spec:
  type: LoadBalancer
  selector:
    app: cloud-router
  ports:
  - name: zenoh
    port: 7448
    targetPort: 7448
```

Get external IP:

```bash
kubectl get svc cloud-router-lb -n shift-v2x
```

## Scaling and High Availability

### Scale Replicas

```bash
kubectl scale deployment edge-service --replicas=3 -n shift-v2x
```

### Pod Disruption Budgets

Ensure minimum availability during maintenance:

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: edge-service-pdb
  namespace: shift-v2x
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app: edge-service
```

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n shift-v2x

# View logs
kubectl logs <pod-name> -n shift-v2x
```

### Services Can't Connect

1. Verify service DNS: `kubectl exec <pod> -- nslookup cloud-router-service`
2. Check network policies: `kubectl get networkpolicies -n shift-v2x`
3. Verify port accessibility: `kubectl port-forward svc/cloud-router-service 7448:7448`

### ConfigMap Not Loaded

```bash
# Verify ConfigMap exists
kubectl get configmap -n shift-v2x

# Check ConfigMap content
kubectl get configmap edge-service-config -o yaml -n shift-v2x
```

## Cleanup

Remove all resources:

```bash
# Delete namespace (removes all resources)
kubectl delete namespace shift-v2x

# Or selectively delete
helm uninstall cloud-router -n shift-v2x
kubectl delete -f k8s/cloud-service/ -n shift-v2x
```

## Production Checklist

- [ ] Images pushed to private registry
- [ ] ConfigMaps created for all services
- [ ] Resource limits configured
- [ ] Health checks configured
- [ ] Logging aggregation set up
- [ ] Monitoring and alerting configured
- [ ] Network policies defined
- [ ] Pod disruption budgets created
- [ ] Backup strategy defined
- [ ] Disaster recovery plan documented

## See Also

- [Docker Compose](docker-compose.md) — Local development
- [Local Environment](local-environment.md) — Quick start
- [YAML Configuration](yaml-config.md) — Service configuration
- [Helm Documentation](https://helm.sh/docs/) — Helm reference