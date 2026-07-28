# HashiCorp Vault Setup for Certificate Management

This guide explains how to use HashiCorp Vault with Docker Compose to securely store and manage TLS certificates for your Zenoh cloud and edge routers.

## Quick Start

### 1. Start Vault

```bash
docker compose -f docker/docker-compose.vault.yml up -d
```

This starts:
- **Vault server** on `http://localhost:8200`
- **Vault data volume** for persistent storage

### 2. Initialize Vault (Dev Mode)

For local development with automatic token generation:

```bash
export VAULT_ADDR=http://localhost:8200
export VAULT_TOKEN=zenoh-dev-token
./scripts/vault-init.sh dev
```

For production-like setup (generates unseal keys):

```bash
./scripts/vault-init.sh prod
```

### 3. Load Certificates into Vault

```bash
# Make sure certificates exist
./scripts/gen-tls.sh zenoh.shift.spindoxlabs.it edge-router

# Load them into Vault
./scripts/vault-load-certs.sh
```

### 4. Verify Setup

```bash
./scripts/vault-verify.sh
```

## Using Vault in Your Applications

### Option A: Retrieve Certificates Before Starting Routers

```bash
# Get certificates from Vault and write to config/tls
./scripts/vault-retrieve-certs.sh cloud-router config/tls
./scripts/vault-retrieve-certs.sh edge-router config/tls

# Then start routers normally
docker compose up -d cloud-router edge-router
```

### Option B: Using Vault CLI Directly

Export environment variables:

```bash
export VAULT_ADDR=http://localhost:8200
export VAULT_TOKEN=zenoh-dev-token
```

List certificates:

```bash
vault kv list secret/tls
```

Get cloud router certificate:

```bash
vault kv get secret/tls/cloud-router
```

Extract certificate to file:

```bash
vault kv get -field=certificate secret/tls/cloud-router > cert.pem
vault kv get -field=private_key secret/tls/cloud-router > key.pem
vault kv get -field=ca_certificate secret/tls/ca > ca.pem
```

### Option C: Using Vault API Directly

```bash
# Get certificate
curl -X GET http://localhost:8200/v1/secret/data/tls/cloud-router \
  -H "X-Vault-Token: zenoh-dev-token" | jq '.data.data'

# Get specific field
curl -X GET http://localhost:8200/v1/secret/data/tls/cloud-router \
  -H "X-Vault-Token: zenoh-dev-token" | jq '.data.data.certificate'
```

## Vault Web UI

Access the Vault UI at `http://localhost:8201` (or your configured port):

1. Click "Method" and select "Token"
2. Enter token: `zenoh-dev-token`
3. Click "Sign in"
4. Navigate to `secret/tls/` to view certificates

## Updating Certificates

When certificates expire or need rotation:

1. Regenerate certificates:
   ```bash
   ./scripts/gen-tls.sh zenoh.shift.spindoxlabs.it edge-router
   ```

2. Reload into Vault:
   ```bash
   ./scripts/vault-load-certs.sh
   ```

3. Retrieve and restart services:
   ```bash
   ./scripts/vault-retrieve-certs.sh --all config/tls
   docker compose restart
   ```

## Production Deployment

### Security Best Practices

1. **Enable TLS for Vault**:
   - Update `docker/config/vault/vault.hcl`
   - Uncomment the TLS listener section
   - Update `docker-compose.vault.yml` to mount certificates

2. **Proper Initialization**:
   - Use production mode (`vault-init.sh prod`)
   - Store unseal keys securely (offline, encrypted)
   - Rotate root token periodically

3. **Authentication Methods**:
   - Replace static tokens with AppRole authentication
   - Use Kubernetes auth for K8s deployments
   - Enable audit logging

4. **Backup Strategy**:
   ```bash
   # Regular backup of Vault data
   docker compose -f docker/docker-compose.vault.yml exec vault \
     vault operator raft snapshot save /vault/data/backup-$(date +%s).snapshot
   ```

5. **Environment Separation**:
   - Development: In-memory with static tokens
   - Staging/Prod: Persistent storage, secure auth, audit logging

### Example Production Configuration

See `VAULT_PRODUCTION.md` for a complete production setup with:
- TLS listener
- File storage backend
- AppRole authentication
- Audit logging
- Backup procedures

## Troubleshooting

### Vault won't start
```bash
# Check logs
docker compose -f docker/docker-compose.vault.yml logs vault

# Ensure port 8200 is not in use
lsof -i :8200
```

### Can't connect to Vault
```bash
# Test connectivity
curl http://localhost:8200/v1/sys/health

# Check Docker network
docker network inspect docker_zenoh
```

### Authentication failed
```bash
# Verify VAULT_TOKEN
echo $VAULT_TOKEN

# Reset token in dev mode
export VAULT_TOKEN=zenoh-dev-token
```

### Certificates not found in Vault
```bash
# Check if they're stored
vault kv list secret/tls

# Reload certificates
./scripts/vault-load-certs.sh
```

## Cleanup

Remove Vault and data:

```bash
# Stop and remove containers
docker compose -f docker/docker-compose.vault.yml down

# Remove persisted data
docker volume rm docker_vault-data

# Or keep data for next startup
docker compose -f docker/docker-compose.vault.yml down --keep-data
```

## References

- [HashiCorp Vault Documentation](https://www.vaultproject.io/docs)
- [Vault Docker Documentation](https://www.vaultproject.io/docs/platform/k8s/run)
- [Vault KV Secrets Engine v2](https://www.vaultproject.io/docs/secrets/kv/kv-v2)
