

setup/network:
	docker network create backbone || true

# Tutorial example

start/example: setup/network
	docker compose -f example/docker-compose.yml up --build

stop:
	docker compose -f example/docker-compose.yml down


# K8s setup

install/cloud-router:
	helm upgrade --install cloud-router ./k8s/cloud-router

start/edge-enabler:
	docker compose -f docker/docker-compose.edge-enabler.yml up

documentation:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -r requirements-docs.txt
	. .venv/bin/activate && mkdocs build && mkdocs serve