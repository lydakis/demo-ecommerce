# Docker Guide - web-store

## Overview
The **web-store** is an e-commerce web storefront REST API built with Node.js and Express.js. This guide provides instructions for building, running, and deploying the containerized application.

## Application Details
- **Service Name**: web-store
- **Language**: JavaScript (Node.js 18)
- **Framework**: Express.js
- **Port**: 3000 (configurable via `PORT` environment variable)
- **Health Check Endpoint**: `GET /health`

## Building the Docker Image

```bash
# From the repository root directory
docker build -f web-store/Dockerfile -t web-store:latest .
```

## Running the Container

### Basic Run (Development)
```bash
docker run -p 3000:3000 web-store:latest
```

### Production Run with Environment Variables
```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-postgres-host \
  -e DB_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue \
  -v /path/to/uploads:/mnt/shared/uploads \
  web-store:latest
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (use secrets manager) | `***` |
| `STRIPE_API_KEY` | Stripe payment API key (use secrets manager) | `sk_live_***` |
| `SESSION_SECRET` | Express session encryption secret (use secrets manager) | `***` |
| `REDIS_URL` | Redis connection URL | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | HTTP server port | `3000` |
| `LOG_LEVEL` | Winston logging level (error, warn, info, debug) | `info` |
| `SHARED_UPLOADS_DIR` | Directory for user-uploaded files | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory for instance-specific cache | `/var/app/cache` |

## Secret Management

⚠️ **IMPORTANT**: Never hardcode secrets in environment variables or configuration files.

### AWS ECS Deployment
Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html):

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
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:stripe-api-key"
      },
      {
        "name": "SESSION_SECRET",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:session-secret"
      }
    ]
  }]
}
```

### AWS EKS Deployment
Use [AWS Secrets Manager or KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html).

## Volume Mounts

### Persistent Storage (Required for Production)
The application requires a shared volume for user-uploaded files:

```bash
-v /path/to/shared/uploads:/mnt/shared/uploads
```

**Recommendation**: Use AWS EFS (Elastic File System) for multi-container deployments to ensure all replicas can access uploaded files.

### ECS Volume Configuration Example
```json
{
  "volumes": [
    {
      "name": "uploads",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-12345678",
        "transitEncryption": "ENABLED"
      }
    }
  ],
  "mountPoints": [
    {
      "sourceVolume": "uploads",
      "containerPath": "/mnt/shared/uploads",
      "readOnly": false
    }
  ]
}
```

## External Dependencies

The application requires the following external services:

### 1. PostgreSQL Database
- **Host**: Configured via `DB_HOST`
- **Port**: 5432
- **Database**: `ecommerce`
- **User**: `webstore`
- **Impact**: Application will fail database queries if unavailable

### 2. Redis
- **Connection**: Configured via `REDIS_URL`
- **Port**: 6379
- **Purpose**: Caching and session storage
- **Impact**: May affect session management

### 3. AWS SQS Queue
- **Queue URL**: Configured via `WORKER_QUEUE_URL`
- **Purpose**: Order processing queue
- **Impact**: Order submission may fail if unavailable

### 4. Stripe Payment API
- **API Key**: Configured via `STRIPE_API_KEY`
- **Purpose**: Payment processing
- **Impact**: Payment processing will fail without valid key

## Health Check

The container includes a built-in health check:
- **Endpoint**: `GET /health`
- **Interval**: 30 seconds
- **Timeout**: 3 seconds
- **Start Period**: 5 seconds
- **Retries**: 3

Test manually:
```bash
curl http://localhost:3000/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "web-store"
}
```

## Logging

The application logs to **stdout** in JSON format, compatible with:
- `docker logs`
- AWS CloudWatch Logs
- ECS/EKS log drivers

View logs:
```bash
docker logs -f web-store
```

## API Endpoints

- `GET /` - Homepage
- `GET /health` - Health check
- `GET /products` - List products (requires database)
- `POST /upload` - Upload file (requires volume mount)
- `POST /orders` - Create order (requires database, SQS, Stripe)

## Troubleshooting

### Container Fails to Start
1. Check database connectivity: `DB_HOST` and `DB_PASSWORD`
2. Verify Redis is accessible: `REDIS_URL`
3. Check logs: `docker logs web-store`

### Database Connection Errors
```
Failed to fetch products: Database error
```
- Verify PostgreSQL is running and accessible
- Check `DB_HOST`, `DB_PASSWORD`, and network connectivity
- Ensure database `ecommerce` exists with user `webstore`

### Upload Failures
```
ENOENT: no such file or directory
```
- Ensure volume mount is configured: `-v /path:/mnt/shared/uploads`
- Check directory permissions (appuser must have write access)

### Session Issues
- Verify Redis is running and accessible via `REDIS_URL`
- Check Redis connectivity from container

## Security Notes

1. **Run as non-root**: Container runs as `appuser` (non-root)
2. **Secrets**: Use AWS Secrets Manager for sensitive values
3. **Network**: Restrict container network access to required services only
4. **Updates**: Regularly update base image and dependencies

## AWS Deployment Examples

### ECS Task Definition (Fargate)
```json
{
  "family": "web-store",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [
    {
      "name": "web-store",
      "image": "account.dkr.ecr.region.amazonaws.com/web-store:latest",
      "portMappings": [
        {
          "containerPort": 3000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "DB_HOST", "value": "prod-db.internal.example.com"},
        {"name": "REDIS_URL", "value": "redis://redis.internal:6379"},
        {"name": "WORKER_QUEUE_URL", "value": "https://sqs.us-east-1.amazonaws.com/123456789/orders"}
      ],
      "secrets": [
        {"name": "DB_PASSWORD", "valueFrom": "arn:aws:secretsmanager:region:account:secret:db-password"},
        {"name": "STRIPE_API_KEY", "valueFrom": "arn:aws:secretsmanager:region:account:secret:stripe-key"},
        {"name": "SESSION_SECRET", "valueFrom": "arn:aws:secretsmanager:region:account:secret:session-secret"}
      ],
      "mountPoints": [
        {
          "sourceVolume": "uploads",
          "containerPath": "/mnt/shared/uploads"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/web-store",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ],
  "volumes": [
    {
      "name": "uploads",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-12345678",
        "transitEncryption": "ENABLED"
      }
    }
  ]
}
```

## Support

For issues or questions about containerization, refer to the AWS Transform documentation.
