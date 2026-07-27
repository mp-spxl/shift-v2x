generate-certificates:
	@echo "Generating TLS certificates..."
	@./scripts/gen-tls.sh

install/cloud-router:
	helm upgrade --install cloud-router ./k8s/cloud-router

start/edge-enabler:
	docker compose -f docker/docker-compose.edge-enabler.yml up