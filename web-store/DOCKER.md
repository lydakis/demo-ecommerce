# Web Store - Docker Documentation

## Overview
This document provides instructions for building and running the web-store application container.

## Application Details
- **Service Name**: web-store
- **Type**: E-commerce web storefront API
- **Framework**: Express.js (Node.js)
- **Port**: 3000
- **Base Image**: public.ecr.aws/amazonlinux/amazonlinux:2023

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

## Running the Container

### Basic Run (Development/Testing)
```bash
docker run -p 3000:3000 web-store:latest
```

### Production Run with Environment Variables
```bash
docker run -d \
  -p 3000:3000 \
  -e DB_HOST=your-database-host \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-secure-password \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e STRIPE_API_KEY=your-stripe-api-key \
  -e SESSION_SECRET=your-session-secret \
  -e WORKER_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue-name \
  -e PORT=3000 \
  -e LOG_LEVEL=info \
  -v /path/to/uploads:/mnt/shared/uploads \
  --name web-store \
  web-store:latest
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (SECRET) | `your-secure-password` |
| `REDIS_URL` | Redis connection URL | `redis://redis-host:6379` |
| `STRIPE_API_KEY` | Stripe payment API key (SECRET) | `sk_live_...` |
| `SESSION_SECRET` | Express session encryption secret (SECRET) | `your-random-secret` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database username | `webstore` |
| `PORT` | HTTP server port | `3000` |
| `LOG_LEVEL` | Winston logging level (info, debug, error, warn) | `info` |
| `SHARED_UPLOADS_DIR` | Directory for user-uploaded files | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory for application cache | `/var/app/cache` |

## Secret Management

⚠️ **IMPORTANT**: Never hardcode secrets in the Dockerfile or pass them via command line in production.

### Recommended Approaches:

#### AWS ECS (Elastic Container Service)
Use AWS Secrets Manager or Systems Manager Parameter Store:
```json
{
  "containerDefinitions": [{
    "secrets": [
      {
        "name": "DB_PASSWORD",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:db-password"
      },
      {
        "name": "STRIPE_API_KEY",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:stripe-key"
      },
      {
        "name": "SESSION_SECRET",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:session-secret"
      }
    ]
  }]
}
```

Documentation: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html

#### AWS EKS (Elastic Kubernetes Service)
Use Kubernetes Secrets with AWS Secrets Manager integration:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: web-store-secrets
type: Opaque
data:
  db-password: <base64-encoded>
  stripe-api-key: <base64-encoded>
  session-secret: <base64-encoded>
```

Documentation: https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html

## Persistent Storage

### Shared Uploads Directory
The application requires persistent storage for user-uploaded files at `/mnt/shared/uploads`.

**Requirements:**
- **Access Mode**: Read-Write
- **Concurrent Access**: Yes (shared across multiple instances)
- **Persistence**: Must survive container restarts

**Recommended Solutions:**
- **AWS EFS (Elastic File System)**: For multi-instance deployments
- **Docker Volume**: For single-instance deployments

#### EFS Mount Example (ECS):
```json
{
  "volumes": [{
    "name": "uploads",
    "efsVolumeConfiguration": {
      "fileSystemId": "fs-12345678",
      "transitEncryption": "ENABLED"
    }
  }],
  "mountPoints": [{
    "sourceVolume": "uploads",
    "containerPath": "/mnt/shared/uploads"
  }]
}
```

#### Docker Volume Example:
```bash
docker volume create web-store-uploads
docker run -v web-store-uploads:/mnt/shared/uploads web-store:latest
```

## Health Check

The application exposes a health check endpoint:
```bash
curl http://localhost:3000/health
```

Expected response:
```json
{"status":"ok"}
```

## External Dependencies

The application requires the following external services to function properly:

### Critical Dependencies (Application will fail without these):
- **PostgreSQL Database** (port 5432): Main ecommerce database
  - Database: `ecommerce`
  - User: `webstore`
  - Must be accessible before container starts

### Optional Dependencies (Degraded functionality without these):
- **Redis** (port 6379): Session storage and caching
- **Stripe API**: Payment processing
- **AWS SQS**: Order queue for background processing

### AWS IAM Permissions
The container requires IAM permissions to access AWS SQS:
- `sqs:SendMessage`
- `sqs:ReceiveMessage`
- `sqs:DeleteMessage`

## Logging

The application logs to **stdout/stderr** in JSON format, making it compatible with container logging drivers.

**Log Level Configuration:**
```bash
docker run -e LOG_LEVEL=debug web-store:latest
```

Available levels: `error`, `warn`, `info`, `debug`

## Troubleshooting

### Container fails to start
1. Check database connectivity: `DB_HOST` must be accessible
2. Verify all required environment variables are set
3. Check container logs: `docker logs <container-id>`

### Database connection errors
```
Error: connect ECONNREFUSED
```
- Verify `DB_HOST` and `DB_PORT` are correct
- Ensure database is running and accessible from container network
- Check database credentials (`DB_USER`, `DB_PASSWORD`)

### Redis connection errors
```
Error: Redis connection failed
```
- Verify `REDIS_URL` is correct
- Ensure Redis is running and accessible
- Application will start but session management will fail

### File upload errors
```
Error: ENOENT: no such file or directory
```
- Ensure `/mnt/shared/uploads` volume is mounted
- Verify appuser has write permissions to the mount

## Security Notes

1. **Non-root User**: Container runs as `appuser` (non-root) for security
2. **Secret Management**: Use AWS Secrets Manager or EKS Secrets for production
3. **Network Security**: Restrict database and Redis access to application security group
4. **HTTPS**: Use a load balancer or reverse proxy to terminate TLS

## Port Mapping

| Container Port | Protocol | Description |
|----------------|----------|-------------|
| 3000 | TCP | HTTP API endpoint |

## Resource Requirements

**Recommended:**
- **CPU**: 0.5 vCPU minimum
- **Memory**: 512 MB minimum
- **Storage**: 1 GB for application + volume for uploads

## Multi-Instance Deployment

For high availability:
1. Deploy multiple container instances behind a load balancer
2. Use EFS for shared `/mnt/shared/uploads` storage
3. Ensure Redis is configured for session sharing
4. Configure sticky sessions on load balancer (if not using Redis sessions)

## Example Docker Compose (Development Only)

```yaml
version: '3.8'
services:
  web-store:
    build:
      context: .
      dockerfile: web-store/Dockerfile
    ports:
      - "3000:3000"
    environment:
      - DB_HOST=postgres
      - DB_PASSWORD=devpassword
      - REDIS_URL=redis://redis:6379
      - STRIPE_API_KEY=sk_test_...
      - SESSION_SECRET=dev-secret
      - WORKER_QUEUE_URL=http://localstack:4566/000000000000/orders
    volumes:
      - uploads:/mnt/shared/uploads
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=ecommerce
      - POSTGRES_USER=webstore
      - POSTGRES_PASSWORD=devpassword
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  uploads:
  pgdata:
```

## Support

For issues or questions, refer to the application source code or contact the development team.
