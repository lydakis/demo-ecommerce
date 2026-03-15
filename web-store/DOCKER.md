# Web Store - Docker Documentation

## Overview
This document provides instructions for building and running the web-store application in a Docker container.

## Application Details
- **Service Name**: web-store
- **Description**: E-commerce web storefront API with Express.js, handling product listings, file uploads, and order processing
- **Base Image**: public.ecr.aws/amazonlinux/amazonlinux:2023
- **Runtime**: Node.js 18
- **Port**: 3000
- **Health Check Endpoint**: `/health`

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  web-store:latest
```

### Run with Environment Variables

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue \
  -e PORT=3000 \
  -e LOG_LEVEL=info \
  -e SHARED_UPLOADS_DIR=/mnt/shared/uploads \
  -e CACHE_DIR=/var/app/cache \
  -v /host/uploads:/mnt/shared/uploads \
  web-store:latest
```

## Environment Variables

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname for ecommerce database | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password for webstore user (SECRET) | `your-secure-password` |
| `STRIPE_API_KEY` | Stripe payment gateway API key for processing payments (SECRET) | `sk_live_...` |
| `SESSION_SECRET` | Express session secret for session encryption (SECRET) | `your-session-secret` |
| `REDIS_URL` | Redis connection URL for caching and session storage | `redis://redis-host:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing worker communication | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | HTTP server port for the web store API | `3000` |
| `LOG_LEVEL` | Winston logging verbosity level (info, debug, error, warn) | `info` |
| `SHARED_UPLOADS_DIR` | Directory path for shared file uploads storage | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory path for local application cache | `/var/app/cache` |

## Secret Management

⚠️ **Important**: The following environment variables contain sensitive information and should be managed securely:
- `DB_PASSWORD`
- `STRIPE_API_KEY`
- `SESSION_SECRET`

### Recommended Secret Handling

For production deployments on AWS:
- **ECS**: Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to inject secrets as environment variables
- **EKS**: Use [AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or KMS encryption for secret management

## Volume Mounts

### Persistent Storage

The application requires persistent storage for user-uploaded files:

| Path | Purpose | Access Mode | Persistence Required |
|------|---------|-------------|---------------------|
| `/mnt/shared/uploads` | Shared persistent storage for user uploaded files (product images, documents) | Read-Write | Yes - Must survive container restarts and be accessible across multiple instances |
| `/var/app/cache` | Local cache directory for instance-specific temporary data | Read-Write | No |

**Example with volume mount:**
```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -v /host/path/uploads:/mnt/shared/uploads \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  web-store:latest
```

For ECS/EKS deployments, use:
- **EFS (Elastic File System)** for `/mnt/shared/uploads` to enable concurrent access across multiple container instances
- **EBS volumes** for single-instance deployments

## External Dependencies

The application requires the following external services to be available:

### Database
- **Type**: PostgreSQL
- **Port**: 5432
- **Database**: ecommerce
- **User**: webstore
- **Description**: Main ecommerce database storing products and orders

### Cache/Session Store
- **Type**: Redis
- **Port**: 6379
- **Description**: Used for caching and session storage

### Message Queue
- **Type**: AWS SQS
- **Description**: Queue for order processing worker communication

### Payment Gateway
- **Type**: Stripe API
- **Description**: Payment processing service

## Health Check

The application exposes a health check endpoint at `/health` that returns:

```json
{
  "status": "healthy",
  "service": "web-store"
}
```

Docker health check is configured to run every 30 seconds.

## Logging

The application logs are sent to stdout in JSON format for container-native logging. Logs can be viewed using:

```bash
docker logs web-store
```

Log level can be controlled via the `LOG_LEVEL` environment variable.

## Testing the Application

Once the container is running, test the endpoints:

```bash
# Health check
curl http://localhost:3000/health

# Homepage
curl http://localhost:3000/

# Products (requires database connection)
curl http://localhost:3000/products
```

## Troubleshooting

### Container fails to start
- Check that all required environment variables are set
- Verify external services (PostgreSQL, Redis) are accessible
- Review logs: `docker logs web-store`

### Database connection errors
- Verify `DB_HOST` is reachable from the container
- Check database credentials (`DB_PASSWORD`)
- Ensure PostgreSQL port 5432 is accessible

### Redis connection errors
- Verify `REDIS_URL` is correct and reachable
- Check Redis port 6379 is accessible

## Security Notes

- The application runs as a non-root user (`appuser`) for security
- Sensitive credentials should never be hardcoded or committed to version control
- Use AWS Secrets Manager or similar secret management solutions for production deployments
- The container includes a health check for monitoring
- File uploads are stored in a configurable directory that should be properly secured

## AWS Deployment Considerations

When deploying to AWS ECS or EKS:
1. Use AWS Secrets Manager for sensitive environment variables
2. Configure EFS for shared persistent storage (`/mnt/shared/uploads`)
3. Set up Application Load Balancer health checks pointing to `/health`
4. Configure CloudWatch Logs for centralized logging
5. Use IAM roles for AWS service access (SQS, Secrets Manager)
6. Consider using AWS Parameter Store for non-sensitive configuration
