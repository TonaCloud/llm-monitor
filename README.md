# LLM Monitor

Production-ready monitoring wrapper for the Anthropic Claude API. Logs every request's latency, token usage, and cost to SQLite, and surfaces the data in a live Streamlit dashboard.

## Features

- **FastAPI proxy** — drop-in wrapper for Claude API calls
- **Per-request logging** — latency, input/output tokens, cost, model, errors
- **Cost tracking** — calculated from real Claude pricing (Haiku / Sonnet)
- **Streamlit dashboard** — live charts, KPI cards, and a recent-requests table; auto-refreshes every 5 seconds
- **Docker Compose** — one command to run everything; API and dashboard share a named volume for the SQLite DB

## Project Structure

```
llm-monitor/
├── app/
│   ├── main.py        # FastAPI app — /chat, /stats, /health endpoints
│   ├── models.py      # Pydantic request/response schemas
│   ├── monitor.py     # Cost calculation per model
│   └── database.py    # SQLite helpers (init, insert, query)
├── dashboard/
│   └── app.py         # Streamlit dashboard
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.dashboard
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup

### 1. Copy and fill in your API key

```bash
cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY
```

### 2. Build and start

```bash
docker compose up --build
```

| Service   | URL                    |
|-----------|------------------------|
| API       | http://localhost:8000  |
| Dashboard | http://localhost:8501  |

## API Endpoints

### POST /chat

Send a chat request to Claude. The default model is `claude-haiku-4-5-20251001`.

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "What is the capital of France?"}],
    "model": "claude-haiku-4-5-20251001",
    "max_tokens": 256
  }'
```

Example response:

```json
{
  "id": "a3f1c2d4-...",
  "model": "claude-haiku-4-5-20251001",
  "content": "The capital of France is Paris.",
  "input_tokens": 15,
  "output_tokens": 9,
  "latency_ms": 432.1,
  "cost_usd": 0.00001481,
  "timestamp": "2026-04-24T10:00:00+00:00"
}
```

### GET /stats

Aggregate statistics across all logged requests.

```bash
curl http://localhost:8000/stats
```

### GET /health

Liveness check.

```bash
curl http://localhost:8000/health
```

### GET /requests?limit=50

Raw recent-requests log (default last 50).

## Pricing Reference

| Model                       | Input ($/M tokens) | Output ($/M tokens) |
|-----------------------------|--------------------|---------------------|
| claude-haiku-4-5-20251001   | $0.25              | $1.25               |
| claude-sonnet-4-6           | $3.00              | $15.00              |

## Dashboard

![Dashboard screenshot placeholder](docs/dashboard.png)

The dashboard shows:
- **KPI cards** — total requests, average latency, total cost, error rate
- **Latency over time** — line chart of successful request latencies
- **Cost by model** — bar chart of cumulative spend per model
- **Recent requests** — sortable table of the last 100 requests
