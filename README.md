# LLM Gateway

A lightweight internal API gateway that gives your company a single endpoint to access any LLM provider (Anthropic, OpenAI, OpenRouter) with full cost and usage tracking built in.

---

## The problem it solves

Without this, every team manages their own API keys, calls providers directly, and you have no visibility into what is being spent or by whom. This gateway centralises all of that — one place for keys, one place for tracking, one endpoint for every model.

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| API framework | FastAPI | Async, fast, auto-generates /docs |
| LLM routing | LiteLLM | Unified interface to 100+ providers, built-in cost calculation |
| Database | SQLite (async) | Zero config, single file, swappable to Postgres |
| ORM | SQLAlchemy (async) | Provider-agnostic, handles migrations cleanly |
| Validation | Pydantic v2 | Request/response type safety |

---

## Project structure

```
llm-gateway/
├── app/
│   ├── main.py                      # FastAPI app, lifespan, CORS, router registration
│   ├── api/v1/
│   │   ├── router.py                # Mounts chat + stats routers under /api/v1
│   │   └── endpoints/
│   │       ├── chat.py              # POST /api/v1/chat — the main endpoint
│   │       └── stats.py             # GET  /api/v1/stats/* — all reporting
│   ├── core/
│   │   ├── config.py                # Pydantic-settings, reads from .env
│   │   └── logging.py               # Structured logging, suppresses noisy libs
│   ├── db/
│   │   ├── session.py               # Async engine, session factory, init_db()
│   │   └── models/
│   │       └── usage_log.py         # SQLAlchemy model — one row per LLM call
│   ├── schemas/
│   │   ├── chat.py                  # ChatRequest, ChatResponse, Message, UsageSummary
│   │   └── stats.py                 # OverviewStats, ModelStats, UserStats, LogEntry
│   └── services/
│       ├── llm_service.py           # Wraps litellm.acompletion, detects provider, calculates cost
│       └── tracking_service.py      # Writes UsageLog rows after every request
├── scripts/
│   └── seed.py                      # Inserts sample data for local testing
├── tests/
│   └── test_chat.py                 # Async tests using httpx + unittest.mock
├── .env.example                     # Copy to .env, fill in keys
└── requirements.txt
```

---

## Quick start

```bash
# 1. Enter the project
cd llm-gateway

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env and add your API keys

# 4. Run
uvicorn app.main:app --reload
```

Server starts at `http://localhost:8000`

---

## Running without API keys (mock mode)

For local dev and testing without real credentials, replace the body of `call_llm` in `app/services/llm_service.py` with:

```python
async def call_llm(model, messages, max_tokens=1000, temperature=0.7):
    await asyncio.sleep(0.1)
    return {
        "id": "mock-id-123",
        "content": f"Mock response from {model}.",
        "prompt_tokens": 20,
        "completion_tokens": 15,
        "total_tokens": 35,
        "cost_usd": 0.000105,
        "latency_ms": 100,
        "provider": detect_provider(model),
    }
```

All tracking, stats, and database writes work normally in mock mode.

---

## Configuration

All config is loaded from `.env` via `app/core/config.py` (pydantic-settings).

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | For Claude models | — | `sk-ant-...` |
| `OPENAI_API_KEY` | For GPT / o-series | — | `sk-...` |
| `OPENROUTER_API_KEY` | For OpenRouter | — | `sk-or-...` |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./gateway.db` | SQLAlchemy async URL |
| `APP_ENV` | No | `development` | `development` or `production` |
| `DEBUG` | No | `false` | Enables SQLAlchemy query logging |
| `LOG_LEVEL` | No | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |

---

## API

### `POST /api/v1/chat`

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-sonnet-4-5",
    "messages": [{"role": "user", "content": "Hello"}],
    "user": "alice",
    "team": "engineering"
  }'
```

**Request fields:**

| Field | Type | Required | Description |
|---|---|---|---|
| `model` | string | Yes | Any LiteLLM model string — `claude-sonnet-4-5`, `gpt-4o`, `openrouter/mistralai/mistral-7b-instruct` |
| `messages` | array | Yes | OpenAI-format message array |
| `user` | string | No | User identifier for cost tracking |
| `team` | string | No | Team identifier for cost tracking |
| `max_tokens` | int | No | Default: 1000 |
| `temperature` | float | No | Default: 0.7 |

**Response:**

```json
{
  "id": "msg_01XFDUDYJgAACzvnptvVoYEL",
  "model": "claude-sonnet-4-5",
  "provider": "anthropic",
  "content": "Hello! How can I help?",
  "usage": {
    "prompt_tokens": 12,
    "completion_tokens": 9,
    "total_tokens": 21
  },
  "cost_usd": 0.000091,
  "latency_ms": 1240
}
```

---

### Stats endpoints

All read from the `usage_logs` SQLite table.

```bash
# Overall totals
curl http://localhost:8000/api/v1/stats/overview

# Cost per model, sorted by spend
curl http://localhost:8000/api/v1/stats/by-model

# Cost per user, sorted by spend
curl http://localhost:8000/api/v1/stats/by-user

# Cost per team
curl http://localhost:8000/api/v1/stats/by-team

# Daily cost and call volume — last 30 days
curl http://localhost:8000/api/v1/stats/by-day

# Raw logs — filterable by user and model
curl "http://localhost:8000/api/v1/stats/logs?limit=20&user=alice"

# Health check
curl http://localhost:8000/health
```

Interactive docs (Swagger UI) at `http://localhost:8000/docs`

---

## Database

SQLite file created automatically at `./gateway.db` on first run. One table: `usage_logs`.

```
usage_logs
├── id                INTEGER  PK autoincrement
├── user              TEXT     indexed
├── team              TEXT     indexed
├── model             TEXT     indexed
├── provider          TEXT     (anthropic | openai | openrouter | unknown)
├── prompt_tokens     INTEGER
├── completion_tokens INTEGER
├── total_tokens      INTEGER
├── cost_usd          REAL     (8 decimal places)
├── latency_ms        INTEGER
├── status            TEXT     (success | error)
├── error_message     TEXT     nullable
└── created_at        DATETIME indexed, UTC
```

**Inspect directly:**

```bash
sqlite3 gateway.db "SELECT model, SUM(cost_usd), COUNT(*) FROM usage_logs GROUP BY model;"
```

**Migrate to PostgreSQL later:**
Change `DATABASE_URL` to `postgresql+asyncpg://user:pass@host/db` and add `asyncpg` to `requirements.txt`. No other code changes needed.

---

## Running tests

```bash
pytest tests/ -v
```

Tests patch `litellm.acompletion` and `litellm.completion_cost` — no real API calls are made.

---

## Seeding sample data

```bash
python scripts/seed.py
```

Inserts 8 sample records across multiple users, teams, and models so stats endpoints return meaningful data immediately.

---

## How cost calculation works

After every successful response, LiteLLM calculates:

```
cost = (prompt_tokens / 1000)     × input_price_per_1k
     + (completion_tokens / 1000) × output_price_per_1k
```

Stored in `cost_usd` with 8 decimal places. LiteLLM's pricing tables are kept up to date with provider changes.

---

## Error handling

Failed requests are:
1. Caught in `llm_service.py`, re-raised as `RuntimeError` with a clean message
2. Still written to `usage_logs` with `status="error"` — failed calls stay visible in tracking
3. Returned to the caller as HTTP 502 with a `detail` field

---

## Known limitations and next steps

| Limitation | Next step |
|---|---|
| No authentication — `user` field is self-reported | Add API key middleware that validates an `Authorization` header |
| SQLite single-writer concurrency | Switch to PostgreSQL before running multiple instances |
| No budget enforcement | Add Redis-backed pre-request check that blocks over-budget users |
| No streaming | Add SSE support using `litellm.acompletion(..., stream=True)` in `chat.py` |
