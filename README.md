# FastAPI Webhook Processor

A resilient, idempotent webhook processing service built with FastAPI and Clean Architecture.

![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688.svg)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg)
![Celery](https://img.shields.io/badge/Celery-5.3-green.svg)

## Features

-  **Clean Architecture**: Strict separation of concerns (Domain, Application, Infrastructure, API).
-  **Idempotency**: Prevents duplicate processing of the same webhook event.
-  **Security**: Signature validation for providers (Stripe, GitHub, etc.).
-  **Async Processing**: Webhooks are queued instantly and processed in background workers.
-  **Retries**: Exponential backoff strategy for failed events.
-  **Observability**: Structured logging with correlation IDs and health checks.
-  **Dockerized**: Ready for production deployment.

## Architecture

```
app/
├── api/            # Presentation layer (endpoints)
├── application/    # Application business rules (use cases, DTOs)
├── domain/         # Enterprise business rules (entities, interfaces)
├── infrastructure/ # External concerns (DB, external tools)
├── workers/        # Background processing (Celery)
└── core/           # Configuration and logging
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Or Python 3.11+ and PostgreSQL/Redis locally

### Running with Docker

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd fastapi-webhook-processor
   ```

2. **Start services**
   ```bash
   docker-compose up -d
   ```

3. **Verify running status**
   ```bash
   curl http://localhost:8000/health
   # {"status":"healthy", ...}
   ```

### Local Development

1. **Install dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```

2. **Start dependencies**
   ```bash
   # You can use docker-compose to start just the DB and Redis
   docker-compose up -d postgres redis
   ```

3. **Run migrations**
   ```bash
   alembic upgrade head
   ```

4. **Start the API**
   ```bash
   uvicorn app.main:app --reload
   ```

5. **Start the Worker**
   ```bash
   celery -A app.workers.tasks worker --loglevel=info
   ```

## API Documentation

Once running, visit:
- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Supported Webhooks

#### General
POST `/webhooks/{provider}`
Generic endpoint that accepts webhooks.

#### Stripe
Requires `Stripe-Signature` header and configured secret.
Events are validated using HMAC-SHA256.

## Configuration

Configuration is managed via environment variables (see `.env.example`).

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection string | `redis://...` |
| `STRIPE_WEBHOOK_SECRET` | Secret for Stripe signature verification | `None` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Testing

Run the test suite:

```bash
pytest
```

Run with coverage:

```bash
pytest --cov=app tests/
```

## License

MIT
