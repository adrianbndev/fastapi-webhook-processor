# Integration Guide / Guía de Integración

[English](#english) | [Español](#español)

---

<a name="english"></a>
## English

This guide explains how to connect your existing services with the webhook processor and how to configure the system for production.

### Integration Structure

The system uses two main files to manage integration with other services:

1. `app/application/handlers.py`: Contains business logic (HTTP calls, transformations, etc.).
2. `app/core/factory.py`: Registers which function to execute for each event type.

### Step 1: Create a Handler

Edit `app/application/handlers.py` to define how to process the event.

```python
async def send_to_my_backend(event: WebhookEvent) -> dict[str, Any]:
    BACKEND_URL = "http://my-internal-service/api/webhook"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            BACKEND_URL,
            json={
                "id": str(event.id),
                "type": event.event_type,
                "data": event.payload
            }
        )
        response.raise_for_status()
        
    return {"status": "sent"}
```

### Step 2: Register the Handler

Edit `app/core/factory.py` to link your function with the events.

```python
def create_process_webhook_use_case(repository: WebhookRepository) -> ProcessWebhookUseCase:
    # ... existing configuration ...
    
    # Option A: Process everything (Wildcard)
    use_case.register_handler("*", send_to_my_backend)
    
    # Option B: Specific events only
    # use_case.register_handler("payment.succeeded", send_to_my_backend)
    
    return use_case
```

### New Webhook Providers

To add support for a new provider that requires signature validation (e.g., Shopify, PayPal):

1. Create a validator in `app/infrastructure/providers/`.
2. Inherit from `WebhookValidator` and implement `validate_signature`.
3. Register the validator in `app/api/dependencies.py` within `get_webhook_validators`.

### Production Deployment

The project includes `Dockerfile` and `docker-compose.yml` ready for use.

#### Environment Variables

Configure the following variables in your `.env` file or CI/CD system:

- `DATABASE_URL`: Connection to PostgreSQL.
- `REDIS_URL`: Connection to Redis.
- `STRIPE_WEBHOOK_SECRET`: Stripe signature secret (optional).
- `APP_ENV`: Set to "production".

#### Docker Commands

```bash
# Build image
docker build -t webhook-processor .

# Start services
docker-compose up -d
```

#### Verification

Access the health endpoint to verify status:

```bash
curl http://localhost:8000/health
```

---

<a name="español"></a>
## Español

Esta guía explica cómo conectar tus servicios existentes con el procesador de webhooks y cómo configurar el sistema para producción.

### Estructura de Integración

El sistema utiliza dos archivos principales para gestionar la integración con otros servicios:

1. `app/application/handlers.py`: Contiene la lógica de negocio (llamadas HTTP, transformaciones, etc).
2. `app/core/factory.py`: Registra qué función ejecutar para cada tipo de evento.

### Paso 1: Crear un Handler

Edita `app/application/handlers.py` para definir cómo procesar el evento.

```python
async def enviar_a_mi_backend(event: WebhookEvent) -> dict[str, Any]:
    URL_BACKEND = "http://mi-servicio-interno/api/webhook"
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            URL_BACKEND,
            json={
                "id": str(event.id),
                "tipo": event.event_type,
                "datos": event.payload
            }
        )
        response.raise_for_status()
        
    return {"estado": "enviado"}
```

### Paso 2: Registrar el Handler

Edita `app/core/factory.py` para vincular tu función con los eventos.

```python
def create_process_webhook_use_case(repository: WebhookRepository) -> ProcessWebhookUseCase:
    # ... configuracion existente ...
    
    # Opción A: Procesar todo (Wildcard)
    use_case.register_handler("*", enviar_a_mi_backend)
    
    # Opción B: Solo eventos específicos
    # use_case.register_handler("pago.realizado", enviar_a_mi_backend)
    
    return use_case
```

### Nuevos Proveedores de Webhooks

Para añadir soporte a un proveedor nuevo que requiera validación de firma (ej. Shopify, PayPal):

1. Crea un validador en `app/infrastructure/providers/`.
2. Hereda de `WebhookValidator` e implementa `validate_signature`.
3. Registra el validador en `app/api/dependencies.py` dentro de `get_webhook_validators`.

### Despliegue en Producción

El proyecto incluye `Dockerfile` y `docker-compose.yml` listos para usar.

#### Variables de Entorno

Configura las siguientes variables en tu archivo `.env` o sistema de CI/CD:

- `DATABASE_URL`: Conexión a PostgreSQL.
- `REDIS_URL`: Conexión a Redis.
- `STRIPE_WEBHOOK_SECRET`: Secreto de firma de Stripe (opcional).
- `APP_ENV`: Establecer a "production".

#### Comandos Docker

```bash
# Construir imagen
docker build -t webhook-processor .

# Arrancar servicios
docker-compose up -d
```

#### Verificación

Accede al endpoint de salud para verificar el estado:

```bash
curl http://localhost:8000/health
```
