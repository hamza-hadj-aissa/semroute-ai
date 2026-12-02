# SemRoute AI

## Local Ollama setup

Start the full stack with Ollama and bootstrap the requested models:

```bash
docker compose up --build -d
```

This will:

- start the FastAPI gateway, Redis, Qdrant, Prometheus, Grafana, and Ollama
- pull the models `qwen:0.5b` and `qwen:3b` automatically through the init container

To inspect the pulled models:

```bash
docker compose exec ollama ollama list
```
