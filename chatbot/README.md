# Chatbot Service (Multi-domain)

This service provides a FastAPI backend for a multi-domain chatbot:
- Cities & Weather (Wikipedia + OpenWeather)
- Research Subjects (Semantic Scholar and optional web scraping via Website Scraper service)
- Product Info (PostgreSQL)

It exposes REST endpoints and a simple Streamlit chat UI. Swagger (OpenAPI) is available at /api/v1/api-docs.

## Tech Stack
- FastAPI, Pydantic
- SQLAlchemy + Alembic (PostgreSQL)
- LangChain (optional routing)
- httpx/requests for APIs
- Streamlit for a simple chat UI

## Environment
Required keys (.env):
- POSTGRES_URL (e.g., Supabase pgbouncer URL)
- OPENWEATHER_API_KEY
- Optional: SCRAPER_API_BASE (e.g., http://localhost:9443)
- LLM: LLM_PROVIDER, CUSTOM_LLM_* or OLLAMA_HOST

## Run locally
- Create `.env` under `chatbot/` (see `.env.example`)
- Install deps
- Run DB migrations: Alembic upgrade head
- Start API: `uvicorn chatbot.api.main:app --reload`
- Start UI: `streamlit run chatbot/ui/app.py`

## Endpoints
- POST `/api/v1/chat/ask`
- GET `/api/v1/products/{name}`
- GET `/health`, `/version`

## Postman
Use utils/openapi_to_postman.py against `/api/v1/openapi.json`.
