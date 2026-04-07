# Docker Container Guide for web-store

## Overview
This document provides instructions for building and running the **web-store** containerized application.

**Application Type**: Express.js REST API web application  
**Language**: Node.js 18  
**Port**: 3000 (HTTP)

## Building the Docker Image

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

**Note**: The build context is the repository root, not the `web-store/` directory.

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DATABASE_HOST=your-db-host \
  -e DATABASE_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e SQS_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue \
  web-store:latest
```

### With Persistent Storage

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -v /host/uploads:/mnt/shared/uploads \
  -e DATABASE_HOST=your-db-host \
  -e DATABASE_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e SQS_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue \
  web-store:latest
```

## Required Environment Variables

| Variable | Required | Secret | Description |
|----------|----------|--------|-------------|
| `DATABASE_HOST` | ✅ Yes | No | PostgreSQL database hostname |
| `DATABASE_PASSWORD` | ✅ Yes | ✅ Yes | PostgreSQL database password |
| `STRIPE_API_KEY` | ✅ Yes | ✅ Yes | Stripe payment gateway API key |
| `SESSION_SECRET` | ✅ Yes | ✅ Yes | Secret key for session management |
| `REDIS_URL` | ✅ Yes | No | Redis connection URL (format: redis://host:port) |
| `SQS_QUEUE_URL` | ✅ Yes | No | AWS SQS queue URL for order messages |

## Optional Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | 3000 | HTTP server port |
| `DATABASE_PORT` | 5432 | PostgreSQL port |
| `DATABASE_NAME` | ecommerce | Database name |
| `DATABASE_USER` | webstore | Database username |
| `LOG_LEVEL` | info | Logging level (debug, info, warn, error) |
| `UPLOADS_DIR` | /mnt/shared/uploads | Directory for user-uploaded files |
| `CACHE_DIR` | /var/app/cache | Directory for application cache |

## Secret Management

⚠️ **Security Warning**: The following secrets were found hardcoded in the source code and have been externalized to environment variables:

- **File: web-store/server.js, Line 12**: Database password (`DATABASE_PASSWORD`)
- **File: web-store/server.js, Line 13**: Stripe API key (`STRIPE_API_KEY`)
- **File: web-store/server.js, Line 14**: Session secret (`SESSION_SECRET`)

**Recommendation**: For production deployments on AWS, use:
- **ECS**: [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS**: [Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or [KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/enable-kms.html)

Never pass secrets as plain text environment variables in production.

## Persistent Storage

### Shared Upload Directory
- **Path**: `/mnt/shared/uploads`
- **Purpose**: User-uploaded files (product images, documents)
- **Access Mode**: Read-Write
- **Persistence Required**: Yes (must survive container restarts)
- **Concurrent Access**: Yes (shared across multiple container instances)

**ECS/EKS Recommendation**: Use Amazon EFS (Elastic File System) for shared storage across multiple tasks/pods.

### Local Cache Directory
- **Path**: `/var/app/cache`
- **Purpose**: Application cache files
- **Access Mode**: Read-Write
- **Persistence Required**: No (ephemeral, instance-specific)

## External Service Dependencies

The application requires the following external services to be available:

### 1. PostgreSQL Database (port 5432)
- **Engine**: PostgreSQL
- **Database**: ecommerce
- **Impact**: Application will fail to serve product catalog and orders if unavailable

### 2. Redis (port 6379)
- **Purpose**: Caching and session storage
- **Impact**: Application may fail to start or have degraded performance

### 3. AWS SQS Queue
- **Purpose**: Order processing message queue
- **Impact**: Order submission will fail if queue is inaccessible

### 4. Stripe Payment Gateway
- **Purpose**: Payment processing
- **Impact**: Order payments will fail if API is unreachable

## Health Check

The container includes a built-in health check:
- **Endpoint**: `GET /health`
- **Interval**: 30 seconds
- **Timeout**: 3 seconds
- **Start Period**: 5 seconds
- **Retries**: 3

**Health Check Response**:
```json
{
  "status": "healthy",
  "service": "web-store"
}
```

## API Endpoints

- `GET /health` - Health check endpoint
- `GET /` - Homepage
- `GET /products` - List products (requires database)
- `POST /upload` - Upload file (requires storage volume)
- `POST /orders` - Submit order (requires database, Stripe, SQS)

## Logging

The application logs to **stdout/stderr** in JSON format, making it compatible with container orchestration platforms (ECS, EKS, Docker).

**Log Format**: JSON  
**Log Level**: Configurable via `LOG_LEVEL` environment variable

## Container User

The application runs as a non-root user (`appuser`) for security best practices.

## Troubleshooting

### Container fails to start
- Check that all required environment variables are set
- Verify external services (PostgreSQL, Redis) are accessible
- Review container logs: `docker logs web-store`

### Database connection errors
- Verify `DATABASE_HOST` and `DATABASE_PASSWORD` are correct
- Ensure PostgreSQL is running and accessible on port 5432
- Check network connectivity between container and database

### Upload failures
- Ensure the uploads volume is mounted correctly
- Verify the volume has write permissions
- Check disk space on the host

### Health check failures
- Verify port 3000 is not blocked by firewall
- Check application logs for startup errors
- Ensure the container has sufficient resources (CPU/memory)

## Production Deployment Recommendations

1. **Use AWS Secrets Manager** for all sensitive credentials
2. **Mount EFS volumes** for shared upload storage in multi-instance deployments
3. **Configure CloudWatch Logs** for centralized logging
4. **Set resource limits** (CPU/memory) appropriate for your workload
5. **Use Application Load Balancer** for traffic distribution
6. **Enable container insights** for monitoring and observability
7. **Implement auto-scaling** based on CPU/memory or request metrics

## AWS ECS Task Definition Example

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
      "image": "<account-id>.dkr.ecr.<region>.amazonaws.com/web-store:latest",
      "portMappings": [
        {
          "containerPort": 3000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_HOST",
          "value": "prod-db.cluster-xxx.us-east-1.rds.amazonaws.com"
        },
        {
          "name": "DATABASE_PORT",
          "value": "5432"
        },
        {
          "name": "DATABASE_NAME",
          "value": "ecommerce"
        },
        {
          "name": "DATABASE_USER",
          "value": "webstore"
        },
        {
          "name": "REDIS_URL",
          "value": "redis://prod-redis.xxx.cache.amazonaws.com:6379"
        },
        {
          "name": "SQS_QUEUE_URL",
          "value": "https://sqs.us-east-1.amazonaws.com/123456789/orders"
        }
      ],
      "secrets": [
        {
          "name": "DATABASE_PASSWORD",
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
      },
      "healthCheck": {
        "command": [
          "CMD-SHELL",
          "node -e \"require('http').get('http://localhost:3000/health', (r) => { process.exit(r.statusCode === 200 ? 0 : 1); }).on('error', () => process.exit(1));\""
        ],
        "interval": 30,
        "timeout": 3,
        "retries": 3,
        "startPeriod": 5
      }
    }
  ],
  "volumes": [
    {
      "name": "uploads",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-xxxxx",
        "transitEncryption": "ENABLED"
      }
    }
  ]
}
```

## Support

For issues or questions about this containerized application, please refer to the application documentation or contact your DevOps team.
