# TLS Authentication

This guide explains how to set up mutual TLS (mTLS) between the cloud and edge Zenoh routers using the `gen-tls.sh` script.

## Overview

SHIFT2SDV supports mutual TLS authentication between routers, where both server (cloud) and client (edge) present certificates signed by a shared Certificate Authority (CA). This ensures encrypted communication and authenticates both ends of the connection.

## Prerequisites

Install [minica](https://github.com/jsha/minica#installation), a simple CA tool used to generate certificates:

```bash
# macOS
brew install minica

# From source (requires Go)
go install github.com/jsha/minica@latest
```

Verify the installation:

```bash
minica --help
```

## Generate Certificates

Run the `gen-tls.sh` script from the repository root, providing the cloud and edge router hostnames:

```bash
./scripts/gen-tls.sh CLOUD_HOSTNAME EDGE_HOSTNAME
```

**Example — local development:**
```bash
./scripts/gen-tls.sh zenoh.local edge-router
```

**Example — production:**
```bash
./scripts/gen-tls.sh cloud-router.domain.test edge-router
```

The script generates the following structure in `config/tls/`:

```
config/tls/
├── minica.pem                           # Shared CA certificate (trust anchor)
├── minica-key.pem                       # Shared CA private key (keep secret)
├── cloud-router.domain.test/
│   ├── cert.pem                         # Cloud router server certificate
│   └── key.pem                          # Cloud router server private key
├── edge-router/
│   ├── cert.pem                         # Edge router client certificate
│   └── key.pem                          # Edge router client private key
└── k8s-tls-secret.yaml                  # Kubernetes Secret manifest
```

## Router Configuration

### Cloud Router (`config/cloud-router.json5`)

Update the TLS section to reference the generated certificates:

```json5
transport: {
  link: {
    tls: {
      listen_certificate: "config/tls/cloud-router.domain.test/cert.pem",
      listen_private_key: "config/tls/cloud-router.domain.test/key.pem",
      root_ca_certificate: "config/tls/minica.pem",
      enable_mtls: true,
    },
  },
},
```

### Edge Router (`config/edge-router.json5`)

Update the TLS section and connect endpoint:

```json5
connect: {
  endpoints: ["tls/cloud-router.domain.test:443"],
},
transport: {
  link: {
    tls: {
      connect_certificate: "config/tls/edge-router/cert.pem",
      connect_private_key: "config/tls/edge-router/key.pem",
      root_ca_certificate: "config/tls/minica.pem",
      enable_mtls: true,
    },
  },
},
```

## Kubernetes Deployment

The script automatically generates a Kubernetes Secret manifest at `config/tls/k8s-tls-secret.yaml`.

Apply it to your cluster:

```bash
kubectl apply -f config/tls/k8s-tls-secret.yaml -n shift-v2x
```

The secret (`cloud-router-tls-secret`) contains `tls.crt`, `tls.key`, and `ca.crt` fields ready for use in the cloud router Helm chart.

## Certificate Renewal

When certificates expire, regenerate them by running the script again:

```bash
# Remove existing certificates first (minica will not overwrite)
rm -rf config/tls/
./scripts/gen-tls.sh cloud-router.domain.test edge-router
```

Then restart the routers and reapply the Kubernetes secret.
