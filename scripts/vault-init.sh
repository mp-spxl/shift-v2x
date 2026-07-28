#!/usr/bin/env bash
# Initialize Vault and store certificates as secrets
# Usage: ./scripts/vault-init.sh [DEV_MODE]
#
# DEV_MODE: If set to "dev", uses dev server token (for local development)
#           Otherwise, generates unseal keys (for production-like setup)

set -eu

VAULT_ADDR="${VAULT_ADDR:-http://localhost:8200}"
DEV_MODE="${1:-dev}"

echo "🔐 Initializing Vault at $VAULT_ADDR (Mode: $DEV_MODE)"

# Wait for Vault to be ready
echo "⏳ Waiting for Vault to be ready..."
for i in {1..30}; do
  if curl -s -f "$VAULT_ADDR/v1/sys/health" > /dev/null 2>&1; then
    echo "✓ Vault is ready"
    break
  fi
  echo "  Attempt $i/30..."
  sleep 2
done

if [ "$DEV_MODE" = "dev" ]; then
  echo "📝 Using dev mode token: zenoh-dev-token"
  export VAULT_TOKEN="zenoh-dev-token"
else
  echo "🔑 Initializing Vault (production mode)..."
  INIT_RESPONSE=$(curl -s -X POST "$VAULT_ADDR/v1/sys/init" \
    -H "Content-Type: application/json" \
    -d '{
      "secret_shares": 5,
      "secret_threshold": 3
    }')
  
  echo "$INIT_RESPONSE" | jq '.' > vault-keys.json
  export VAULT_TOKEN=$(echo "$INIT_RESPONSE" | jq -r '.root_token')
  
  echo "⚠️  Save these keys securely:"
  echo "$INIT_RESPONSE" | jq '.keys'
  echo ""
  echo "Root Token saved in environment"
fi

# Enable KV secrets engine (v2)
echo "📦 Enabling KV secrets engine..."
curl -s -X POST "$VAULT_ADDR/v1/sys/mounts/secret" \
  -H "X-Vault-Token: $VAULT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "kv",
    "options": {
      "version": "2"
    }
  }' || echo "  (Engine may already be enabled)"

echo ""
echo "✅ Vault initialization complete!"
echo ""
echo "Next steps:"
echo "1. Load certificates: ./scripts/vault-load-certs.sh"
echo "2. Verify setup: ./scripts/vault-verify.sh"
echo ""
echo "Export VAULT_TOKEN to use Vault CLI:"
echo "  export VAULT_TOKEN='$VAULT_TOKEN'"
echo "  export VAULT_ADDR='$VAULT_ADDR'"
