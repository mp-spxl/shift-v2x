#!/usr/bin/env bash
# Load TLS certificates into Vault
# Usage: ./scripts/vault-load-certs.sh

set -eu

VAULT_ADDR="${VAULT_ADDR:-http://localhost:8200}"
VAULT_TOKEN="${VAULT_TOKEN:-zenoh-dev-token}"
TLS_DIR="$(dirname "$0")/../config/tls"

echo "📁 Loading certificates from $TLS_DIR"

if [ ! -d "$TLS_DIR" ]; then
  echo "❌ Error: $TLS_DIR not found"
  echo "Run ./scripts/gen-tls.sh first to generate certificates"
  exit 1
fi

# Helper function to load certificate pair
load_cert() {
  local name=$1
  local cert_path=$2
  local key_path=$3
  local ca_path=${4:-"$TLS_DIR/minica.pem"}
  
  if [ ! -f "$cert_path" ] || [ ! -f "$key_path" ]; then
    echo "⚠️  Skipping $name: missing cert or key"
    return
  fi
  
  echo "📤 Loading $name..."
  
  curl -s -X POST "$VAULT_ADDR/v1/secret/data/tls/$name" \
    -H "X-Vault-Token: $VAULT_TOKEN" \
    -H "Content-Type: application/json" \
    -d @- << EOF > /dev/null
{
  "data": {
    "certificate": $(cat "$cert_path" | jq -Rs .),
    "private_key": $(cat "$key_path" | jq -Rs .),
    "ca_certificate": $([ -f "$ca_path" ] && cat "$ca_path" | jq -Rs . || echo '""')
  }
}
EOF
  
  echo "  ✓ $name stored in secret/data/tls/$name"
}

# Load cloud router certificates
load_cert "cloud-router" \
  "$TLS_DIR/zenoh.shift.spindoxlabs.it/cert.pem" \
  "$TLS_DIR/zenoh.shift.spindoxlabs.it/key.pem"

# Load edge router certificates
load_cert "edge-router" \
  "$TLS_DIR/edge-router/cert.pem" \
  "$TLS_DIR/edge-router/key.pem"

# Load shared CA certificate
if [ -f "$TLS_DIR/minica.pem" ]; then
  echo "📤 Loading CA certificate..."
  curl -s -X POST "$VAULT_ADDR/v1/secret/data/tls/ca" \
    -H "X-Vault-Token: $VAULT_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"data\": {\"certificate\": $(cat "$TLS_DIR/minica.pem" | jq -Rs .)}}" > /dev/null
  echo "  ✓ CA certificate stored in secret/data/tls/ca"
fi

echo ""
echo "✅ All certificates loaded into Vault!"
echo ""
echo "View secrets with:"
echo "  vault kv list secret/tls"
echo "  vault kv get secret/tls/cloud-router"
echo "  vault kv get secret/tls/edge-router"
