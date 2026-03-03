# Web Store Docker Container

## Overview
The Web Store is a Node.js Express-based REST API service that provides e-commerce functionality including product listings, order processing, and file uploads.

## Building the Image

```bash
docker build -f web-store/Dockerfile -t web-store .
```

## Running the Container

### Required Environment Variables
The following environment variables MUST be set:

- `DB_HOST` - PostgreSQL database hostname
- `DB_PASSWORD` - PostgreSQL database password (sensitive)
- `STRIPE_API_KEY` - Stripe payment processing API key (sensitive)
- `SESSION_SECRET` - Session encryption secret (sensitive)
- `REDIS_URL` - Redis connection URL for session storage
- `WORKER_QUEUE_URL` - AWS SQS queue URL for order processing

### Optional Environment Variables
- `PORT` - Server port (default: 3000)
- `DB_NAME` - Database name (default: ecommerce)
- `DB_USER` - Database username (default: webstore)
- `DB_PORT` - Database port (default: 5432)
- `UPLOADS_DIR` - File upload directory (default: /app/uploads)
- `CACHE_DIR` - Cache directory (default: /app/cache)

### Example Docker Run Command

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=sk_live_your_stripe_key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -v /path/to/uploads:/app/uploads \
  web-store
```

## API Endpoints

- `GET /health` - Health check endpoint
- `GET /` - Welcome message
- `GET /products` - List products from database
- `POST /upload` - File upload endpoint
- `POST /orders` - Process new orders

## External Dependencies
The application requires the following external services:

1. **PostgreSQL Database** (port 5432)
   - Must contain 'products' and 'orders' tables
   - User must have SELECT/INSERT/UPDATE permissions

2. **Redis Server** (port 6379)
   - Used for session storage and caching

3. **Stripe Payment Service**
   - Valid API key required for payment processing

4. **AWS SQS Queue** (optional)
   - For order processing integration with worker service

## Persistent Storage
The application uses two directories that should be mounted as volumes:

- `/app/uploads` - User uploaded files (requires persistent storage)
- `/app/cache` - Application cache (can be ephemeral)

### Volume Mount Example
```bash
docker run -v /host/uploads:/app/uploads -v /host/cache:/app/cache web-store
```

## Secret Management
For production deployments, consider using:
- **ECS**: [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS**: [Kubernetes secrets with AWS integration](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

## Health Monitoring
- Health check endpoint: `GET /health`
- Application logs to stdout in JSON format
- Container includes built-in health check

## Container Specifications
- **Base Image**: Amazon Linux 2023
- **Runtime**: Node.js 20 with npm
- **Runtime User**: appuser (non-root)
- **Exposed Port**: 3000
- **Working Directory**: /app
- **Health Check**: Built-in via /health endpoint