# AI Fitness Companion (GymApp)

A beginner-friendly web app for gym members. It explains fitness basics, walks you through exercises step by step, and logs meals from plain-language descriptions with estimated nutrition.

The app is meant to complement a trainer, not replace one. All content is educational only and is not medical advice.

> Status: beta (MVP). See [Current status](#current-status) before using it with real users.

## Features

- **Accounts:** sign up, log in, onboarding profile (experience, goal, diet, units), account deletion.
- **Learn:** a reviewed topic library grouped into categories, plus an "Ask a question" chat.
  - *Library mode* searches the knowledge base with RAG (pgvector) and falls back to LLM general knowledge when nothing close enough is found.
  - *General mode* answers directly from the LLM.
- **Exercises:** name search with warm-up / main / cool-down and muscle-group filters. Each exercise has images, setup and execution steps, and an exercise-specific chat. Searches with no library match fall back to an AI overview.
- **Nutrition:** type a meal in plain language, confirm the detected foods and grams, and save. Daily totals, per-item edit and delete, and 14-day history. The LLM calls a web search tool to look up nutrition per 100 g, and the backend scales it to your portion.
- **Safety:** deterministic screening before any LLM call (medical, injury, self-harm, eating disorder, prompt injection), output filtering, per-user LLM rate limits, an AI kill switch, a "Report a problem" form, and legal pages.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit (Python) |
| Backend API | FastAPI, Uvicorn |
| Database | PostgreSQL 16 with pgvector (Docker) |
| ORM | SQLAlchemy 2.0, psycopg 3 |
| LLM | Groq (Llama 3.3 70B for text, a Qwen model for vision) |
| Embeddings | sentence-transformers, `BAAI/bge-small-en-v1.5` (local, 384 dims) |
| Web search | Tavily (food macros, via LLM tool calling), ddgs (exercise and topic fallbacks) |
| Auth | bcrypt password hashing, HS256 JWT (24 h) |
| Config | pydantic-settings, `.env` |
| Tests and evals | pytest, `backend/evals`, GitHub Actions |

## Architecture

```mermaid
flowchart TD
    Browser --> FE["Streamlit frontend<br/>frontend/app.py"]
    FE -->|HTTP + JWT| API["FastAPI backend<br/>backend/app/main.py"]
    API --> Routers["Routers: auth, account, profile,<br/>library, exercises, nutrition, ai, reports"]
    Routers --> Services["Services: safety screen, embeddings,<br/>LLM wrapper, food matching,<br/>web search, content checks"]
    Services --> DB[("PostgreSQL + pgvector")]
    Routers --> DB
    Services --> Groq["Groq API"]
    Services --> Search["Tavily / DuckDuckGo"]
```

The frontend never talks to the database or AI providers directly. All requests go through the API.

## Repository layout

```
backend/
  app/            FastAPI app: routers, services, models, config, security
  evals/          Safety and quality evals (python -m evals.run)
  scripts/        Content and data pipelines (ingest, review, seed)
  tests/          Backend unit tests
frontend/
  app.py          Streamlit UI
  api_client.py   HTTP client for the API
  legal.py, privacy.py   Legal text shown in the app
  tests/          Frontend tests
docker-compose.yml  PostgreSQL + pgvector service
start_app.sh      Starts everything and streams logs
stop_app.sh       Stops the app and the database
```

## Prerequisites

- Python 3.11+ (tested with 3.14)
- Docker (Docker Desktop or Docker Engine with Compose)
- A Groq API key (for AI features)
- Optional: a Tavily API key (food macro lookups), a Hugging Face token (downloading the embedding model)

## Getting started

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url> GymApp
cd GymApp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The first run downloads the `bge-small-en-v1.5` embedding model (about 130 MB).

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Required | Notes |
|---|---|---|
| `POSTGRES_PASSWORD` | Yes | Used by Docker Compose. Set a real value. |
| `POSTGRES_PORT` | No | Defaults to `5433`. |
| `DATABASE_URL` | Yes | Must match the Postgres user, password, and port above. |
| `SECRET_KEY` | Yes | At least 32 random characters. |
| `GROQ_API_KEY` | For AI | Without it, AI features are disabled; the library and exercises still work. |
| `GROQ_TEXT_MODEL`, `GROQ_VISION_MODEL` | No | Model names; see `.env.example`. |
| `HF_TOKEN`, `HF_EMBEDDING_MODEL` | No | Embedding model settings. |
| `TAVILY_API_KEY` | No | Needed for food macro lookups from web search. |
| `API_BASE_URL` | No | Defaults to `http://127.0.0.1:8000`. |
| `AI_ENABLED` | No | Set to `false` to turn off all LLM calls (kill switch). |
| `WEB_SEARCH_ENABLED` | No | Set to `false` to stop sending queries to web search. |

Never commit `.env`. It is listed in `.gitignore`.

### 3. Start the app

The easiest way is the included script. It starts Postgres in Docker, waits for it, starts the API and frontend, opens the browser, and streams the logs. Press `Ctrl+C` to stop the API and frontend.

```bash
./start_app.sh
```

To stop everything, including the database container:

```bash
./stop_app.sh
```

### 4. Manual start (alternative)

```bash
docker compose up -d
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
.venv/bin/streamlit run frontend/app.py --server.port 8501
```

Tables are created automatically when the API starts.

### 5. Open the app

- App: http://localhost:8501
- API status: http://127.0.0.1:8000/status
- API docs (development only): http://127.0.0.1:8000/docs

## Loading content

The library and exercise content comes from the pipelines in `backend/scripts/`. These scripts need the database to be running and, for some steps, an API key. Read the docstring at the top of each script before running it. Content is only shown when its `review_status` is `approved`.

## Running tests and evals

```bash
cd backend
python -m pytest -q tests

cd ../frontend
python -m pytest -q tests

cd ../backend
python -m evals.run
```

CI runs the same commands in `.github/workflows/evals.yml`.

## Configuration and safety switches

- `AI_ENABLED=false`: turns off every LLM call. The UI shows a banner and hides chat. Restart the API after changing it.
- `WEB_SEARCH_ENABLED=false`: stops all web search queries.
- `SUPPORT_EMAIL`: shown to users in the frontend. Without it, the app points to "Report a problem".

## Troubleshooting

- **Port 5433 refused:** the database is not running. Run `docker compose up -d` and check `docker compose ps`.
- **`permission denied` on the Docker socket:** add your user to the `docker` group, then log out and back in.
- **Ports 8000 or 8501 in use:** run `./stop_app.sh`, or stop the process using the port.
- **AI features show "temporarily unavailable":** check `GROQ_API_KEY` and `AI_ENABLED`.
- **Streamlit deprecation warning about `st.components.v1.html`:** harmless for now, but it needs fixing before June 2026.

## Current status

Built and tested:
- Accounts, onboarding, profile editing, account deletion
- Topic library and exercise library with search and filters
- Library and general chat, exercise chat, AI overviews
- Meal logging with confirm screen, edit, delete, daily totals, 14-day history
- Problem reports, legal pages, consent records, kill switch

Not built yet:
- Nutrition targets, saved meals, voice input, bookmarks, exercise equipment filters
- Library search box (the Learn tab uses the chat for questions)
- Meal photo logging from the UI (the API accepts images)
- Using goal and diet preferences to change targets or suggestions

Before any public launch, see `LAUNCH_CHECKLIST.md`. It covers HTTPS, secrets management, database encryption and backups, the legal review, and the paid search API.

## Contributing

1. Create a branch from `main`.
2. Run the tests and evals before opening a pull request.
3. Do not commit `.env`, logs, or the `.venv` folder.

## Disclaimer

This app is educational only. It does not provide medical advice, diagnosis, or treatment. Consult a qualified professional before starting an exercise or diet program, especially if you have an injury or medical condition.
