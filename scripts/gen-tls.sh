#!/usr/bin/env sh
# Generate TLS certificates for mutual TLS (mTLS) between cloud and edge routers.
# Uses minica (https://github.com/jsha/minica) following the Zenoh TLS guide:
# https://zenoh.io/docs/manual/tls/#appendix-tls-certificates-creation
#
# Generates the following directory structure with a single shared CA:
#   config/tls/
#   ├── minica.pem                  — Shared CA certificate (used by both routers)
#   ├── minica-key.pem              — Shared CA private key
#   ├── <CLOUD_HOSTNAME>/
#   │   ├── cert.pem                — Cloud router server certificate
#   │   └── key.pem                 — Cloud router server private key
#   ├── <EDGE_HOSTNAME>/
#   │   ├── cert.pem                — Edge router client certificate
#   │   └── key.pem                 — Edge router client private key
#   └── k8s-tls-secret.yaml         — Kubernetes Secret manifest
#
# Usage:
#   ./scripts/gen-tls.sh CLOUD_HOSTNAME EDGE_HOSTNAME
#
# Example:
#   ./scripts/gen-tls.sh zenoh.shift.spindoxlabs.it edge-router

set -eu

# Check if minica is installed
if ! command -v minica >/dev/null 2>&1; then
  echo "Error: minica is not installed or not in PATH" >&2
  echo "" >&2
  echo "Install minica from: https://github.com/jsha/minica#installation" >&2
  exit 1
fi

if [ -z "${1:-}" ] || [ -z "${2:-}" ]; then
  echo "Usage: $0 CLOUD_HOSTNAME EDGE_HOSTNAME" >&2
  echo "" >&2
  echo "  CLOUD_HOSTNAME: The hostname of the cloud router (e.g., zenoh.shift.spindoxlabs.it)" >&2
  echo "  EDGE_HOSTNAME:  The hostname of the edge router (e.g., edge-router)" >&2
  exit 1
fi
CLOUD_HOSTNAME="$1"
EDGE_HOSTNAME="$2"
OUT_DIR="$(dirname "$0")/../config/tls"

mkdir -p "$OUT_DIR"

echo "==> Generating certificates with a single shared CA"
cd "$OUT_DIR"
minica --domains "$CLOUD_HOSTNAME"
minica --domains "$EDGE_HOSTNAME"
cd - >/dev/null

echo "==> Generating Kubernetes TLS secret manifest"
cat > "$OUT_DIR/k8s-tls-secret.yaml" <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: cloud-router-tls-secret
type: kubernetes.io/tls
data:
  tls.crt: $(base64 -w0 < "$OUT_DIR/$CLOUD_HOSTNAME/cert.pem")
  tls.key: $(base64 -w0 < "$OUT_DIR/$CLOUD_HOSTNAME/key.pem")
  ca.crt: $(base64 -w0 < "$OUT_DIR/minica.pem")
YAML

echo ""
echo "Done. Files written to ${OUT_DIR}/"
echo ""
echo "Certificate directory structure created:"
echo "  ${OUT_DIR}/"
echo "    ├── minica.pem              (Shared CA certificate)"
echo "    ├── minica-key.pem          (Shared CA private key)"
echo "    ├── ${CLOUD_HOSTNAME}/"
echo "    │   ├── cert.pem            (Cloud router certificate)"
echo "    │   └── key.pem             (Cloud router private key)"
echo "    ├── ${EDGE_HOSTNAME}/"
echo "    │   ├── cert.pem            (Edge router certificate)"
echo "    │   └── key.pem             (Edge router private key)"
echo "    └── k8s-tls-secret.yaml"
echo ""
echo "Next steps:"
echo "  1. Update cloud-router.json5 for mTLS:"
echo "       \"listen_certificate\": \"${OUT_DIR}/${CLOUD_HOSTNAME}/cert.pem\","
echo "       \"listen_private_key\": \"${OUT_DIR}/${CLOUD_HOSTNAME}/key.pem\","
echo "       \"root_ca_certificate\": \"${OUT_DIR}/minica.pem\","
echo "       \"enable_mtls\": true"
echo ""
echo "  2. Update edge-router.json5 for mTLS:"
echo "       \"connect_certificate\": \"${OUT_DIR}/${EDGE_HOSTNAME}/cert.pem\","
echo "       \"connect_private_key\": \"${OUT_DIR}/${EDGE_HOSTNAME}/key.pem\","
echo "       \"root_ca_certificate\": \"${OUT_DIR}/minica.pem\","
echo "       \"enable_mtls\": true"
echo ""
echo "  3. Apply the Kubernetes secret to your cluster:"
echo "       kubectl apply -f ${OUT_DIR}/k8s-tls-secret.yaml"
echo ""
echo "For more details, see: https://zenoh.io/docs/manual/tls/"
