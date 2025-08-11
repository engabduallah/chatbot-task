# Intelligent Multi-Domain Chatbot

[![Python Version](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status](https://img.shields.io/badge/status-production_ready-brightgreen.svg)]()

A professional, production-ready FastAPI application providing AI-powered chat services with multi-domain support, robust architecture, and a seamless developer experience.

---

## 🚀 Live Demo

- **Interactive UI**: [https://chatbot-dev.damashai.com/](https://chatbot-dev.damashai.com/)
- **API Documentation (Swagger)**: [https://chatbot-dev.damashai.com/api/v1/api-docs](https://chatbot-dev.damashai.com/api/v1/api-docs)
- **GitHub Repository**: [https://github.com/engabduallah/chatbot-task](https://github.com/engabduallah/chatbot-task)

---

## 📖 Table of Contents

- [🎯 The Problem](#-the-problem)
- [💡 The Solution](#-the-solution)
- [✨ Features](#-features)
- [🏗️ Architecture &amp; Design Philosophy](#️-architecture--design-philosophy)
  - [Core Principles (SOLID)](#core-principles-solid)
  - [Project Structure](#project-structure)
  - [Hybrid Intent Classification System](#hybrid-intent-classification-system)
- [🛠️ Tech Stack](#️-tech-stack)
- [🏁 Getting Started: Local Development](#-getting-started-local-development)
  - [Prerequisites](#prerequisites)
  - [Quick Start with Docker](#quick-start-with-docker)
  - [Development Workflow](#development-workflow)
  - [Local Service URLs](#local-service-urls)
- [🌐 External API Integrations](#-external-api-integrations)
  - [OpenWeatherMap API](#openweathermap-api)
  - [Wikipedia API](#wikipedia-api)
  - [Semantic Scholar API](#semantic-scholar-api)
- [☁️ Production Deployment](#️-production-deployment)
  - [Vercel Deployment](#vercel-deployment)
  - [Production vs. Development Stack](#production-vs-development-stack)
- [🔌 API Endpoints &amp; Usage](#-api-endpoints--usage)
  - [Complete API Reference](#complete-api-reference)
  - [Request/Response Schemas](#requestresponse-schemas)
  - [Usage Examples](#usage-examples)
- [🏥 Health Monitoring](#-health-monitoring)
- [⚙️ Configuration](#️-configuration)
- [🔧 Troubleshooting](#-troubleshooting)
- [🚀 Performance &amp; Optimization](#-performance--optimization)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🎯 The Problem

Modern applications require intelligent, human-like interaction. Building a chatbot that can understand diverse user requests (e.g., checking weather, searching for products, finding academic papers) typically involves complex, brittle code with hard-coded logic. This approach is difficult to maintain, scale, and enhance with true natural language understanding.

## 💡 The Solution

This project provides a robust, multi-domain chatbot backend that solves these challenges. It leverages a sophisticated **hybrid intent classification system**, combining the speed and reliability of regex with the intelligence of Large Language Models (LLMs).

The architecture is built on **SOLID principles**, ensuring the codebase is modular, scalable, and easy to maintain. It's a production-ready solution that offers a seamless user experience and a clean, well-documented developer workflow.

## ✨ Features

- **Multi-Domain Intelligence**: Seamlessly handles queries about Weather, Research, City Information, and Products.
- **Hybrid Intent Classification**:
  - **🤖 AI Mode**: Intelligent, context-aware intent detection using LLMs.
  - **⚡ Regex Mode**: Fast, reliable pattern-matching as a robust fallback.
  - **🛡️ Auto-Fallback**: Gracefully switches from AI to Regex mode if the LLM service is unavailable.
- **Flexible LLM Integration**: Supports multiple LLM providers (OpenAI, Ollama, etc.) with a factory pattern for easy extension.
- **JSON-Driven Prompts**: Centralized prompt management in `prompts/system_prompts.json` for easy editing and version control without code changes.
- **Production-Ready Architecture**: Built with SOLID principles, dependency injection, and a clean service-layer architecture.
- **Real-time Health Monitoring**: Comprehensive health checks for all critical dependencies (Database, Weather API, Vector DB, etc.).
- **Modern UI**: Responsive web interface for chat, product management, and health status, with a toggle to switch between AI and Regex modes.
- **Database Management**: Uses SQLAlchemy with Alembic for schema migrations and a repository pattern for data access.
- **Containerized Environment**: Fully containerized with Docker for consistent development and production environments.

## 🏗️ Architecture & Design Philosophy

This backend is engineered to professional standards, emphasizing scalability, maintainability, and best practices.

### Core Principles (SOLID)

1. **Single Responsibility Principle (SRP)**: Each module has a distinct responsibility (e.g., `services` for business logic, `crud` for data access, `endpoints` for API presentation).
2. **Open/Closed Principle (OCP)**: The system is open for extension but closed for modification. For example, new LLM providers can be added without altering existing code, thanks to the factory pattern.
3. **Liskov Substitution Principle (LSP)**: All LLM provider implementations adhere to a common interface, making them interchangeable.
4. **Interface Segregation Principle (ISP)**: Services depend on lean, specific interfaces, promoting loose coupling.
5. **Dependency Inversion Principle (DIP)**: High-level modules depend on abstractions (e.g., service interfaces), not on concrete implementations. Dependencies are managed via FastAPI's injection system.

### Project Structure

```
chatbot/
├── core/                   # Core application configuration, utilities, and intent engine
├── crud/                   # Data Access Layer (Repository Pattern)
├── endpoints/              # API Layer (Routers and Endpoints)
├── models/                 # SQLAlchemy Database Models
├── prompts/                # Centralized JSON-based LLM prompt templates
├── schemas/                # Pydantic schemas for API validation
├── services/               # Business Logic Layer (SRP in action)
│   ├── llm/                # LLM provider factory and implementations
│   └── orchestrator.py     # Central service to route user requests
├── ui/                     # Static files for the frontend UI
├── scripts/                # Helper scripts for development (start/stop)
├── main.py                 # Application entry point
├── Dockerfile              # Container definition for the application
├── docker-compose.local.yml # Local development environment setup
└── vercel.json             # Configuration for Vercel deployment
```

### Hybrid Intent Classification System

The chatbot's "brain" is a dual-mode system that ensures both intelligence and reliability:

1. **AI-Powered Intent Detection**: When enabled, user messages are sent to an LLM, which classifies the intent and extracts entities based on carefully crafted prompts. This allows for nuanced, natural language understanding.
2. **Regex-Based Fallback**: If the LLM is disabled or fails, the system seamlessly falls back to a highly optimized, priority-ordered regex engine. This guarantees that the service remains operational and responsive at all times.
3. **User Control**: The frontend includes a toggle, allowing users to switch between the two modes, providing both a "smart" and a "fast" experience.

## 🛠️ Tech Stack

- **Backend**: **FastAPI**, **Python 3.12+**
- **Database**: **PostgreSQL** with **SQLAlchemy** (ORM) and **Alembic** (Migrations)
- **Data Validation**: **Pydantic**
- **LLM Integration**: Multi-provider support (Ollama, OpenAI, etc.)
- **Vector Store**: **Upstash Vector** (Production) / **Redis** (Local)
- **Containerization**: **Docker** & **Docker Compose**
- **Deployment**: **Vercel**
- **Frontend**: Simple **HTML, CSS, JavaScript**
- **External APIs**: OpenWeatherMap, Wikipedia, Semantic Scholar

## 🏁 Getting Started: Local Development

The entire local development environment is managed with Docker Compose for a one-command setup.

### Prerequisites

- **Docker & Docker Compose**: [Install Docker](https://docs.docker.com/get-docker/)
- **Git**: [Install Git](https://git-scm.com/book/en/v2/Getting-Started-Installing-Git)

### Quick Start with Docker

1. **Clone the Repository**

   ```bash
   git clone https://github.com/engabduallah/chatbot-task.git
   cd chatbot-task/chatbot
   ```
2. **Configure Environment**
   Copy the example environment file. This contains all the defaults needed for local development.

   ```bash
   cp .env.local.example .env.local
   ```

   Open `.env.local` and add your API keys for external services:

   ```env
   OPENWEATHER_API_KEY="your_key_here"
   SEMANTIC_SCHOLAR_API_KEY="your_key_here"
   ```
3. **Start All Services**
   Use the PowerShell script or `docker-compose` to launch the entire stack. The first launch may take a few minutes to download images and build containers.

   ```powershell
   # On Windows
   .\scripts\start-dev.ps1
   ```

   ```bash
   # On Linux/macOS
   chmod +x scripts/start-dev.sh
   ./scripts/start-dev.sh
   ```

   This command starts the FastAPI backend, PostgreSQL database, Redis, and a local Ollama LLM server.
4. **Run Database Migrations**
   Once the services are running, apply the database schema.

   ```bash
   docker-compose -f docker-compose.local.yml exec chatbot alembic upgrade head
   ```
5. **Access the Application**
   You're all set!

   - **Web UI**: [http://localhost:8000](http://localhost:8000)
   - **API Docs**: [http://localhost:8000/api/v1/api-docs](http://localhost:8000/api/v1/api-docs)

### Development Workflow

- **Stop Services**:

  ```powershell
  # On Windows
  .\scripts\stop-dev.ps1
  ```

  ```bash
  # On Linux/macOS
  ./scripts/stop-dev.sh
  ```
- **View Logs**:

  ```bash
  docker-compose -f docker-compose.local.yml logs -f chatbot
  ```
- **Clean Restart (Removes all data)**:

  ```bash
  docker-compose -f docker-compose.local.yml down -v
  ```

### Local Service URLs

- **Chatbot API & UI**: `http://localhost:8000`
- **PostgreSQL**: `localhost:5432`
- **Redis**: `localhost:6379`
- **Ollama LLM**: `http://localhost:11434`

## 🌐 External API Integrations

The chatbot integrates with several external APIs to provide comprehensive multi-domain functionality:

### OpenWeatherMap API

**Purpose**: Provides real-time weather data and forecasts for any location worldwide.

**Features**:

- Current weather conditions
- 7-day weather forecasts
- Support for multiple units (metric, imperial, kelvin)
- Geocoding for city name resolution

**Integration**:

- **Service**: `services/weather_service.py`
- **Endpoints**: `/api/v1/weather/current`, `/api/v1/weather/forecast`
- **API Key Required**: `OPENWEATHER_API_KEY`
- **Rate Limits**: 1,000 calls/day on free tier

**Example Usage**:

```bash
# Get current weather
curl -X POST http://localhost:8000/api/v1/weather/current \
  -H "Content-Type: application/json" \
  -d '{"location": "London", "units": "metric"}'

# Get weather forecast
curl -X POST http://localhost:8000/api/v1/weather/forecast \
  -H "Content-Type: application/json" \
  -d '{"location": "Paris", "days": 5}'
```

### Wikipedia API

**Purpose**: Provides comprehensive city and geographical information from Wikipedia.

**Features**:

- City demographics and statistics
- Historical information
- Geographic coordinates
- Population data
- Area and administrative details

**Integration**:

- **Service**: `services/city_service.py`
- **Endpoints**: `/api/v1/city/info`, `/api/v1/city/search/{query}`
- **No API Key Required**: Uses public Wikipedia API
- **Rate Limits**: 200 requests/second (generous)

**Example Usage**:

```bash
# Get city information
curl -X POST http://localhost:8000/api/v1/city/info \
  -H "Content-Type: application/json" \
  -d '{"city_name": "Tokyo"}'

# Search for cities
curl http://localhost:8000/api/v1/city/search/new?limit=5
```

### Semantic Scholar API

**Purpose**: Provides access to academic research papers and scientific literature.

**Features**:

- Search academic papers by topic, author, or keywords
- Paper abstracts and metadata
- Citation counts and venue information
- Author information and affiliations
- Publication year filtering

**Integration**:

- **Service**: `services/research_service.py`
- **Endpoints**: `/api/v1/research/search`, `/api/v1/research/paper/{paper_id}`
- **API Key Optional**: `SEMANTIC_SCHOLAR_API_KEY` (recommended for higher rate limits)
- **Rate Limits**: 100 requests/5 minutes without key, 1000/5 minutes with key

**Example Usage**:

```bash
# Search research papers
curl -X POST http://localhost:8000/api/v1/research/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning", "limit": 10, "year_filter": "2020-2024"}'

# Get paper details
curl http://localhost:8000/api/v1/research/paper/paper_id_here?include_summary=true
```

## ☁️ Production Deployment

### Vercel Deployment

**Live Deployment Information**:

- **GitHub Repository**: [https://github.com/engabduallah/chatbot-task](https://github.com/engabduallah/chatbot-task)
- **Live Application**: [https://chatbot-dev.damashai.com/](https://chatbot-dev.damashai.com/)
- **Live API Documentation**: [https://chatbot-dev.damashai.com/api/v1/api-docs](https://chatbot-dev.damashai.com/api/v1/api-docs)

**Production Tech Stack**:

- **Backend**: FastAPI + Uvicorn
- **Frontend**: HTML + Tailwind CSS (basic implementation)
- **Database**: PostgreSQL via Supabase (Free tier)
- **Vector DB**: Upstash Vector with bge-large-en-v1.5 and dot product similarity (Free tier)
- **LLM**: Local Ollama + privately hosted LLM
- **Hosting**: Vercel with automatic CI/CD on main branch merges

**Deployment Configuration**:

The `vercel.json` file configures the build process:

```json
{
    "builds": [
      {
        "src": "main.py",
        "use": "@vercel/python"
      }
    ],
    "routes": [
      {
        "src": "/(.*)",
        "dest": "main.py"
      }
    ]
}
```

**Step-by-Step Deployment Instructions**:

1. **Fork the Repository**

   ```bash
   # Fork https://github.com/engabduallah/chatbot-task
   git clone https://github.com/YOUR_USERNAME/chatbot-task.git
   cd chatbot-task
   ```
2. **Set Up External Services**

   - **Supabase**: Create a free PostgreSQL database
   - **Upstash**: Create a free Vector database
   - **Get API Keys**: OpenWeatherMap, Semantic Scholar (optional)
3. **Deploy to Vercel**

   - Connect your GitHub repository to Vercel
   - Set the root directory to `chatbot/`
   - Configure environment variables in Vercel dashboard using `.env.example` as reference
4. **Environment Variables for Production**

   ```env
   # Database
   DATABASE_URL="your_supabase_postgresql_url"

   # Vector Database
   UPSTASH_VECTOR_URL="your_upstash_vector_url"
   UPSTASH_VECTOR_TOKEN="your_upstash_vector_token"

   # External APIs
   OPENWEATHER_API_KEY="your_openweather_key"
   SEMANTIC_SCHOLAR_API_KEY="your_semantic_scholar_key"

   # LLM Configuration
   LLM_PROVIDER="custom_http"  # or your preferred provider
   CUSTOM_LLM_API_URL="your_llm_endpoint"
   ```
5. **Database Setup**

   - Vercel will automatically run migrations on deployment
   - Seed data will be populated via Alembic migrations

**Automatic CI/CD**:

- Every push to `main` branch triggers automatic deployment
- Build logs are available in Vercel dashboard
- Zero-downtime deployments with instant rollback capability

**Note**: For website scraping functionality, there's a separate service available at [Website Scraper Repo](https://github.com/engabduallah/website-scraper), though it wasn't used in this project.

### Production vs. Development Stack

| Component            | Development (Local) | Production (Cloud)       |
| -------------------- | ------------------- | ------------------------ |
| **Database**   | Local PostgreSQL    | Supabase                 |
| **Vector DB**  | Local Redis         | Upstash Vector           |
| **LLM**        | Local Ollama        | Qwen Model from Ai Light |
| **Deployment** | Docker Compose      | Vercel                   |

## 🔌 API Endpoints & Usage

The API follows RESTful principles and is fully documented with interactive Swagger UI. All endpoints return JSON responses with consistent error handling and validation.

### Complete API Reference

The chatbot provides a comprehensive REST API with the following endpoint categories:

#### **🏠 Core Application**

- `GET /` - Serve the main chatbot UI
- `GET /health` - Basic health check
- `GET /health/comprehensive` - Detailed health check of all dependencies

#### **💬 Chat Endpoints**

- `POST /api/v1/chat/ask` - Main chat endpoint for AI interactions
- `POST /api/v1/chat/conversation` - Continue existing conversation with context
- `GET /api/v1/chat/health` - Chat service health check
- `GET /api/v1/chat/intents` - Get supported chat intents and descriptions

#### **🛍️ Product Management**

- `GET /api/v1/products/` - List all products (with pagination)
- `POST /api/v1/products/` - Create a new product
- `GET /api/v1/products/{name}` - Get specific product by name
- `PUT /api/v1/products/{name}` - Update existing product
- `DELETE /api/v1/products/{name}` - Delete product
- `POST /api/v1/products/search` - Advanced product search with filters
- `GET /api/v1/products/health` - Product service health check

#### **🏙️ City Information**

- `POST /api/v1/city/info` - Get comprehensive city information
- `GET /api/v1/city/search/{query}` - Search cities by name
- `GET /api/v1/city/health` - City service health check

#### **🌤️ Weather Services**

- `POST /api/v1/weather/current` - Get current weather for location
- `POST /api/v1/weather/forecast` - Get weather forecast (1-7 days)
- `GET /api/v1/weather/current/{location}` - Simple GET endpoint for current weather
- `GET /api/v1/weather/health` - Weather service health check

#### **📚 Research & Academic Papers**

- `POST /api/v1/research/search` - Search research papers with AI summaries
- `POST /api/v1/research/summarize` - Generate AI summary of specific paper
- `GET /api/v1/research/search/{query}` - Simple GET endpoint for paper search
- `GET /api/v1/research/paper/{paper_id}` - Get detailed paper information
- `GET /api/v1/research/health` - Research service health check

#### **🔍 Health Monitoring**

- `GET /health/database` - Database connection health
- `GET /health/weather` - Weather API health
- `GET /health/research` - Research API health
- `GET /health/city` - City/Wikipedia API health
- `GET /health/vector` - Vector database health

### Request/Response Schemas

The API uses strongly-typed Pydantic schemas for validation:

**Chat Request**:

```json
{
  "message": "string",
  "session_id": "string (optional)",
  "user_id": "string (optional)",
  "provider_override": "string (optional)",
  "include_sources": false,
  "stream": false
}
```

**Chat Response**:

```json
{
  "request_id": "string",
  "timestamp": "2025-08-10T23:49:43.761779",
  "reply": "AI assistant response",
  "intent": "detected_intent_category",
  "confidence": 0.95,
  "sources": [],
  "usage": {},
  "session_id": "string",
  "meta": {}
}
```

**Product Creation**:

```json
{
  "name": "string",
  "price": "number or string",
  "description": "string (optional)",
  "category": "string (optional)"
}
```

**Weather Request**:

```json
{
  "location": "string",
  "country_code": "string (optional)",
  "units": "metric" // metric, imperial, or kelvin
}
```

**Research Request**:

```json
{
  "query": "string",
  "limit": 10,
  "year_filter": "2020-2024 (optional)",
  "fields_of_study": ["Computer Science"],
  "include_summary": true
}
```

### Core Endpoints

*This section has been consolidated into the Complete API Reference above for better organization.*

### Usage Examples

#### **Chat Interactions**

```bash
# Basic chat with weather query
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the weather in Paris?"}'

# Chat with LLM provider override
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Research about artificial intelligence", 
    "provider_override": "openai",
    "include_sources": true
  }'

# Continue conversation with context
curl -X POST http://localhost:8000/api/v1/chat/conversation \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me more about that",
    "session_id": "user_session_123"
  }'
```

#### **Product Management**

```bash
# List all products
curl http://localhost:8000/api/v1/products/?skip=0&limit=10

# Create new product
curl -X POST http://localhost:8000/api/v1/products/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Wireless Headphones",
    "price": 99.99,
    "description": "High-quality noise-canceling headphones",
    "category": "Electronics"
  }'

# Search products with filters
curl -X POST http://localhost:8000/api/v1/products/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "smartphone",
    "category": "Electronics",
    "min_price": 100,
    "max_price": 1000
  }'

# Update product
curl -X PUT http://localhost:8000/api/v1/products/Wireless%20Headphones \
  -H "Content-Type: application/json" \
  -d '{"price": 89.99, "description": "Updated description"}'
```

#### **Weather Services**

```bash
# Get current weather (POST)
curl -X POST http://localhost:8000/api/v1/weather/current \
  -H "Content-Type: application/json" \
  -d '{"location": "London", "units": "metric"}'

# Get weather forecast
curl -X POST http://localhost:8000/api/v1/weather/forecast \
  -H "Content-Type: application/json" \
  -d '{"location": "New York", "days": 5, "units": "imperial"}'

# Simple weather GET endpoint
curl "http://localhost:8000/api/v1/weather/current/Tokyo?units=metric"
```

#### **Research & Academic Papers**

```bash
# Search research papers
curl -X POST http://localhost:8000/api/v1/research/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning applications",
    "limit": 5,
    "year_filter": "2020-2024",
    "include_summary": true
  }'

# Get specific paper details
curl "http://localhost:8000/api/v1/research/paper/abc123?include_summary=true"

# Simple research search
curl "http://localhost:8000/api/v1/research/search/quantum%20computing?limit=10"
```

#### **City Information**

```bash
# Get city information
curl -X POST http://localhost:8000/api/v1/city/info \
  -H "Content-Type: application/json" \
  -d '{"city_name": "Barcelona"}'

# Search for cities
curl "http://localhost:8000/api/v1/city/search/san?limit=5"
```

#### **Health Monitoring**

```bash
# Basic health check
curl http://localhost:8000/health

# Comprehensive health check
curl http://localhost:8000/health/comprehensive

# Specific service health checks
curl http://localhost:8000/health/database
curl http://localhost:8000/health/weather
curl http://localhost:8000/health/research
curl http://localhost:8000/api/v1/chat/health
```

## 🏥 Health Monitoring

The application provides a suite of health check endpoints essential for production monitoring:

- `/health`: Basic "I'm alive" check.
- `/health/comprehensive`: Checks all dependencies.
- `/health/database`: Checks the database connection.
- `/health/weather`: Checks the OpenWeather API key.
- `/health/research`: Checks the Semantic Scholar API.
- `/health/vector`: Checks the Vector DB connection.

## ⚙️ Configuration

Configuration is managed via environment variables, following 12-factor app principles. Create a `.env` file for production or set variables in your deployment service.

### Environment-Specific Configurations

**Local Development (.env.local)**:

```env
# Use local services
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/chatbot_db"
LLM_PROVIDER="ollama"
OLLAMA_HOST="http://localhost:11434"
```

**Production (.env)**:

```env
# Use cloud services
DATABASE_URL="your_supabase_postgresql_url"
UPSTASH_VECTOR_URL="your_upstash_vector_url"
UPSTASH_VECTOR_TOKEN="your_upstash_vector_token"
LLM_PROVIDER="custom_http"
CUSTOM_LLM_API_URL="your_hosted_llm_endpoint"
```

### Configuration Files

- **`.env.example`**: Template with all available environment variables
- **`.env.local.example`**: Template for local development
- **`core/config.py`**: Pydantic settings class that validates and loads configuration
- **`prompts/system_prompts.json`**: LLM prompt templates (JSON-driven for easy editing)

## 🔧 Troubleshooting

### Common Issues and Solutions

#### **🐳 Docker Issues**

**Services won't start**:

```bash
# Check Docker daemon is running
docker --version
docker-compose --version

# Check for port conflicts
docker-compose -f docker-compose.local.yml ps
netstat -tulpn | grep :8000
```

**Database connection errors**:

```bash
# Wait for PostgreSQL to be ready (can take 30-60 seconds)
docker-compose -f docker-compose.local.yml logs postgres

# Restart chatbot service after DB is ready
docker-compose -f docker-compose.local.yml restart chatbot

# Check database connection manually
docker-compose -f docker-compose.local.yml exec postgres psql -U postgres -d chatbot_db -c "SELECT 1;"
```

#### **🤖 LLM Issues**

**LLM service unavailable**:

```bash
# Check Ollama status
curl http://localhost:11434/api/version

# Pull required model manually
docker-compose -f docker-compose.local.yml exec ollama ollama pull llama3.2:1b

# Check model list
docker-compose -f docker-compose.local.yml exec ollama ollama list
```

**LLM responses are slow**:

- Switch to regex mode in the UI toggle
- Use smaller models for development (llama3.2:1b)
- Check system resources (RAM/CPU usage)

#### **🌐 API Integration Issues**

**Weather API errors**:

```bash
# Test OpenWeather API key
curl "https://api.openweathermap.org/data/2.5/weather?q=London&appid=YOUR_API_KEY"

# Check health endpoint
curl http://localhost:8000/health/weather
```

**Research API rate limits**:

- Add `SEMANTIC_SCHOLAR_API_KEY` for higher rate limits
- Reduce request frequency in development
- Check rate limit headers in responses

#### **📊 Database Issues**

**Migration errors**:

```bash
# Check current migration version
docker-compose -f docker-compose.local.yml exec chatbot alembic current

# Run migrations manually
docker-compose -f docker-compose.local.yml exec chatbot alembic upgrade head

# Reset database (removes all data)
docker-compose -f docker-compose.local.yml down -v
docker-compose -f docker-compose.local.yml up -d postgres
# Wait for postgres to be ready, then run migrations
```

#### **🚀 Production Deployment Issues**

**Vercel build failures**:

- Check Python version compatibility (3.12+)
- Verify `requirements.txt` includes all dependencies
- Check Vercel build logs for specific errors
- Ensure `vercel.json` is properly configured

**Environment variable issues**:

- Verify all required env vars are set in Vercel dashboard
- Check for typos in variable names
- Test with minimal configuration first

### Debug Commands

```bash
# View real-time logs
docker-compose -f docker-compose.local.yml logs -f chatbot

# Check all service health
curl http://localhost:8000/health/comprehensive | jq '.'

# Test specific endpoints
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "test", "use_llm_intent": false}' | jq '.'

# Check database content
docker-compose -f docker-compose.local.yml exec postgres psql -U postgres -d chatbot_db -c "SELECT * FROM products;"
```

## 🚀 Performance & Optimization

### Response Time Optimization

- **Hybrid Intent Classification**: Falls back to fast regex when LLM is slow
- **Database Indexing**: Optimized queries with proper indexes
- **Connection Pooling**: Efficient database connection management
- **Async Operations**: Non-blocking I/O for concurrent requests

### Memory Management

- **Efficient Imports**: Lazy loading of heavy dependencies
- **Response Streaming**: Large responses can be streamed
- **Cache Management**: Intelligent caching of frequently accessed data

### Production Considerations

- **Health Checks**: Comprehensive monitoring for all dependencies
- **Graceful Degradation**: System remains functional when external services fail
- **Rate Limiting**: Built-in protection against abuse
- **Error Handling**: User-friendly error messages without exposing internals

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Create a feature branch.
2. Make your changes.
3. Test locally using the Docker setup.
4. Submit a pull request for review.

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## 📄 Author

Abduallah Damash [(9) Abduallah Damash | LinkedIn](https://www.linkedin.com/in/engabduallah/)
