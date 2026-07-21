# SHIFT2SDV V2X setup

Tutorial to setup an Edge-to-cloud communication based on Eclipse Zenoh:

- edge service -> edge router -> cloud router -> cloud service

## Repository Layout

- `docker-compose.yml`: local topology orchestration
- `config/`: Zenoh router configurations
- `services/edge-service/`: Python publisher container
- `services/cloud-service/`: Python subscriber container
- `docs/`: MkDocs content
- `mkdocs.yml`: MkDocs site configuration

## Run

```bash
docker compose down --remove-orphans
docker compose up -d --build
```

Check publishers/subscribers:

```bash
docker compose logs edge-service --tail=50
docker compose logs cloud-service --tail=50
```

## Documentation

Install docs dependencies and preview:

```bash
python -m pip install -r requirements-docs.txt
mkdocs serve
```

Open `http://127.0.0.1:8000`.

## Tutorial

Follow the edge client tutorial in `docs/tutorial/edge-to-cloud-client.md` to send data from an edge client and receive it in cloud service.
# shift-v2x
