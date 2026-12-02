# SemRoute AI

SemRoute AI is an OpenAI-style chat API that chooses a model based on prompt
complexity. It uses Redis and Qdrant to cache responses, Ollama for lower
complexity requests, and Groq for higher complexity requests. The stack also
includes Prometheus and Grafana for monitoring.

## How requests are handled

Requests to `POST /v1/chat/completions` follow this path:

1. The prompt scanner checks the latest message. Prompts it flags are
   rejected with HTTP 403.
2. Redis is checked for an exact prompt match. If there is no match, Qdrant is
   checked for a semantically similar prompt.
3. If neither cache has a response, a heuristic score routes the request:
   - Low complexity uses `qwen2.5:0.5b` through Ollama.
   - Medium complexity uses `qwen2.5:3b` through Ollama.
   - High complexity uses the configured Groq model.
4. Non-streaming model responses are saved to the caches for later requests.

The exact cache uses a one-hour Redis expiration. The semantic cache uses
`all-MiniLM-L6-v2` embeddings and accepts a match when its cosine similarity
score is greater than `0.92`.

## Requirements

- Docker with the Compose plugin
- A Groq API key
- Available host ports: `3000`, `6333`, `6379`, `8000`, `9090`, and `11434`

The API requires `GROQ_API_KEY` at startup, including when you are testing
requests that route to Ollama.

## Configure and start

Create a `.env` file in the repository root:

```env
GROQ_API_KEY=your_groq_api_key
```

Build and start the services:

```bash
docker compose up --build -d
```

The stack includes the API, Redis, Qdrant, Ollama, Prometheus, and Grafana.
The `ollama-init` service waits for Ollama, then downloads the two configured
Qwen models. The initial download and API image build can take several minutes.
Model weights and service data are kept in Docker volumes.

Useful commands:

```bash
docker compose ps
docker compose logs -f gateway
docker compose logs ollama-init
docker compose exec ollama ollama list
docker compose down
```

`docker compose down` stops and removes the containers but leaves the named
volumes in place.

## Configuration

Settings can be provided through `.env`. Compose supplies the internal Redis,
Qdrant, and Ollama URLs when running the full stack.

| Variable | Default | Description |
| --- | --- | --- |
| `GROQ_API_KEY` | Required | API key used for Groq requests |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Groq API base URL |
| `GROQ_DEFAULT_MODEL` | `openai/gpt-oss-20b` | Model used for high-complexity prompts |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL; Compose sets this to `http://ollama:11434` |
| `TINY_MODEL_NAME` | `qwen2.5:0.5b` | Ollama model for low-complexity prompts |
| `SMALL_MODEL_NAME` | `qwen2.5:3b` | Ollama model for medium-complexity prompts |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `QDRANT_URL` | `http://localhost:6333` | Qdrant connection URL |
| `LLM_TIMEOUT` | `30` | Upstream request timeout in seconds |

## API

Send a chat completion request:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "What is the capital of France?"}
    ]
  }'
```

The request accepts a `messages` array and optional `temperature`, `max_tokens`,
and `stream` fields. The response follows the standard chat-completion shape
with an `id`, `model`, and `choices` array.

Interactive API documentation is available at
[http://localhost:8000/docs](http://localhost:8000/docs).

## Monitoring

- Prometheus: [http://localhost:9090](http://localhost:9090)
- Grafana: [http://localhost:3000](http://localhost:3000)
- API metrics: [http://localhost:8000/metrics](http://localhost:8000/metrics)

Grafana is configured with the `admin` username and password. These credentials
are for local development; change them before making Grafana accessible beyond
your machine.

The application metrics include cache hits and misses, routing decisions,
provider latency and errors, complexity scores, blocked prompts, and the number
of in-flight requests.

## Troubleshooting

- If the API cannot call a local model, check `docker compose logs ollama-init`
  and confirm the model is listed with `docker compose exec ollama ollama list`.
- If a Groq request fails, check that `GROQ_API_KEY` is set correctly in `.env`.
- If a service does not start, inspect its logs with
  `docker compose logs <service>` and check that its host port is available.
