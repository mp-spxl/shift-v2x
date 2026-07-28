#!/usr/bin/env bash
# Verify Vault setup and certificates
# Usage: ./scripts/vault-verify.sh

set -eu

VAULT_ADDR="${VAULT_ADDR:-http://localhost:8200}"
VAULT_TOKEN="${VAULT_TOKEN:-zenoh-dev-token}"

echo "🔍 Verifying Vault setup..."
echo ""

# Check Vault connectivity
echo "1️⃣  Checking Vault connectivity..."
if curl -s -f "$VAULT_ADDR/v1/sys/health" > /dev/null; then
  echo "  ✓ Vault is accessible at $VAULT_ADDR"
else
  echo "  ❌ Cannot reach Vault at $VAULT_ADDR"
  exit 1
fi

# Check authentication
echo ""
echo "2️⃣  Checking authentication..."
AUTH_RESPONSE=$(curl -s -X GET "$VAULT_ADDR/v1/auth/token/lookup-self" \
  -H "X-Vault-Token: $VAULT_TOKEN" 2>&1 || echo "")

if echo "$AUTH_RESPONSE" | jq -e '.data' > /dev/null 2>&1; then
  echo "  ✓ Authentication successful"
else
  echo "  ❌ Authentication failed - invalid token"
  exit 1
fi

# List available secrets
echo ""
echo "3️⃣  Listing certificates in Vault..."
SECRETS=$(curl -s -X LIST "$VAULT_ADDR/v1/secret/metadata/tls" \
  -H "X-Vault-Token: $VAULT_TOKEN" 2>&1 || echo "")

if echo "$SECRETS" | jq -e '.data.keys' > /dev/null 2>&1; then
  echo "  ✓ Available certificates:"
  echo "$SECRETS" | jq -r '.data.keys[]' | sed 's/^/    - /'
else
  echo "  ⚠️  No certificates found in Vault"
  echo "     Run: ./scripts/vault-load-certs.sh"
fi

# Verify certificate content
echo ""
echo "4️⃣  Verifying certificate integrity..."
for cert in cloud-router edge-router; do
  CERT_DATA=$(curl -s -X GET "$VAULT_ADDR/v1/secret/data/tls/$cert" \
    -H "X-Vault-Token: $VAULT_TOKEN" 2>&1 || echo "")
  
  if echo "$CERT_DATA" | jq -e '.data.data.certificate' > /dev/null 2>&1; then
    CERT_PEM=$(echo "$CERT_DATA" | jq -r '.data.data.certificate')
    SUBJECT=$(echo "$CERT_PEM" | openssl x509 -noout -subject 2>/dev/null | sed 's/subject=//')
    echo "  ✓ $cert:"
    echo "    Subject: $SUBJECT"
  else
    echo "  ⚠️  $cert: certificate not found"
  fi
done

echo ""
echo "✅ Verification complete!"
