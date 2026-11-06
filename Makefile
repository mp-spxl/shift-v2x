setup/venv:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

setup/network:
	docker network create backbone || true

# Tutorial example

start/example: setup/network
	docker compose -f example/docker-compose.yml up --build

stop:
	docker compose -f example/docker-compose.yml down

test:
	if [ -f .venv/bin/activate ]; then . .venv/bin/activate; fi; \
	python3 -m pytest libs/tests


# K8s setup

install/cloud-router:
	helm upgrade --install cloud-router ./k8s/cloud-router

start/edge-enabler:
	docker compose -f docker/docker-compose.edge-enabler.yml up

documentation:
	. .venv/bin/activate && mkdocs build && mkdocs serve