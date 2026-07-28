#!/usr/bin/env bash
# Retrieve certificates from Vault and write to local files
# Usage: ./scripts/vault-retrieve-certs.sh [CERT_NAME] [OUTPUT_DIR]
#
# Examples:
#   ./scripts/vault-retrieve-certs.sh cloud-router
#   ./scripts/vault-retrieve-certs.sh edge-router ./certs-output
#   ./scripts/vault-retrieve-certs.sh --all        # Retrieve all certificates

set -eu

VAULT_ADDR="${VAULT_ADDR:-http://localhost:8200}"
VAULT_TOKEN="${VAULT_TOKEN:-zenoh-dev-token}"
CERT_NAME="${1:-}"
OUTPUT_DIR="${2:-.}"

if [ -z "$CERT_NAME" ]; then
  echo "Usage: $0 [CERT_NAME|--all] [OUTPUT_DIR]"
  echo ""
  echo "Available certificates:"
  echo "  cloud-router  - Cloud router TLS certificates"
  echo "  edge-router   - Edge router TLS certificates"
  echo "  ca            - Shared CA certificate"
  echo "  --all         - Retrieve all certificates"
  exit 1
fi

# Helper function to retrieve and write certificate
retrieve_cert() {
  local name=$1
  local out_dir=$2
  
  echo "📥 Retrieving $name from Vault..."
  
  local response=$(curl -s -X GET "$VAULT_ADDR/v1/secret/data/tls/$name" \
    -H "X-Vault-Token: $VAULT_TOKEN")
  
  if echo "$response" | jq -e '.data.data.certificate' > /dev/null 2>&1; then
    mkdir -p "$out_dir/$name"
    
    # Extract and write certificate
    echo "$response" | jq -r '.data.data.certificate' > "$out_dir/$name/cert.pem"
    echo "  ✓ Certificate written to $out_dir/$name/cert.pem"
    
    # Extract and write private key
    if echo "$response" | jq -e '.data.data.private_key' > /dev/null 2>&1; then
      echo "$response" | jq -r '.data.data.private_key' > "$out_dir/$name/key.pem"
      chmod 600 "$out_dir/$name/key.pem"
      echo "  ✓ Private key written to $out_dir/$name/key.pem (mode: 0600)"
    fi
  elif echo "$response" | jq -e '.data.data.certificate' > /dev/null 2>&1; then
    # CA certificate (only has certificate, no key)
    mkdir -p "$out_dir"
    echo "$response" | jq -r '.data.data.certificate' > "$out_dir/ca.pem"
    echo "  ✓ CA certificate written to $out_dir/ca.pem"
  else
    echo "  ❌ Certificate not found in Vault"
    return 1
  fi
}

if [ "$CERT_NAME" = "--all" ]; then
  retrieve_cert "cloud-router" "$OUTPUT_DIR"
  retrieve_cert "edge-router" "$OUTPUT_DIR"
  retrieve_cert "ca" "$OUTPUT_DIR"
else
  retrieve_cert "$CERT_NAME" "$OUTPUT_DIR"
fi

echo ""
echo "✅ Certificates retrieved successfully!"
