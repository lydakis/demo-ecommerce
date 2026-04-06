# Docker Container Guide for web-store

## Overview

This document provides instructions for building and running the **web-store** containerized application.

**Service Type:** Express.js web application  
**Language:** Node.js 18  
**Port:** 3000 (configurable via `PORT` environment variable)

## Building the Docker Image

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

**Note:** The build context is the repository root, not the `web-store` directory.

## Running the Container

### Basic Run (Development/Testing)

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  web-store:latest
```

### Production Run with Environment Variables

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-database-host \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-secure-password \
  -e STRIPE_API_KEY=your-stripe-api-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/your-account/orders \
  -e PORT=3000 \
  -v /path/to/uploads:/mnt/shared/uploads \
  web-store:latest
```

## Environment Variables

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (⚠️ **SECRET**) | `your-secure-password` |
| `STRIPE_API_KEY` | Stripe payment API key (⚠️ **SECRET**) | `sk_live_...` |
| `SESSION_SECRET` | Express session encryption secret (⚠️ **SECRET**) | `your-session-secret` |
| `REDIS_URL` | Redis connection URL | `redis://10.0.1.50:6379` |
| `QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database username | `webstore` |
| `PORT` | HTTP server port | `3000` |
| `UPLOADS_DIR` | Directory for user file uploads | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory for local cache | `/var/app/cache` |

## Secret Management

⚠️ **Security Warning:** The following environment variables contain sensitive credentials and should **NEVER** be hardcoded or committed to version control:

- `DB_PASSWORD` - Database password
- `STRIPE_API_KEY` - Stripe payment API key (live key)
- `SESSION_SECRET` - Session encryption secret

### Recommended Secret Management

For production deployments on AWS, use one of the following secure methods:

#### AWS ECS with Secrets Manager
```json
{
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
}
```

**Documentation:** [ECS Secrets Management](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)

#### AWS EKS with Secrets Manager or KMS
- Use [AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)
- Use [KMS encryption for Kubernetes secrets](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

## Volume Mounts

### Persistent Storage (Required)

The application requires a **persistent volume** for user-uploaded files:

```bash
-v /path/to/uploads:/mnt/shared/uploads
```

**Important:** This volume must:
- Be persistent (survive container restarts)
- Support concurrent read/write access (if running multiple replicas)
- Be shared across all web server instances

**Recommended AWS Solutions:**
- **Amazon EFS** (Elastic File System) - for multi-instance deployments
- **Amazon EBS** (Elastic Block Store) - for single-instance deployments

### Local Cache (Optional)

The application uses `/var/app/cache` for instance-specific caching. This does **not** need to be persistent and can use ephemeral container storage.

## External Service Dependencies

The application requires the following external services to function properly:

### 1. PostgreSQL Database
- **Engine:** PostgreSQL
- **Port:** 5432 (default)
- **Database:** `ecommerce`
- **Required Tables:** `products` (with columns for product data)
- **Impact:** Application will fail to serve product listings if database is unavailable

### 2. Redis
- **Port:** 6379 (default)
- **Purpose:** Session storage and caching
- **Impact:** Application may fail to start or lose session data if Redis is unavailable

### 3. AWS SQS Queue
- **Purpose:** Order processing queue
- **Impact:** Order submission will fail if queue is not accessible
- **Requires:** Valid AWS credentials (IAM role or environment variables)

### 4. Stripe API
- **Purpose:** Payment processing
- **Impact:** Payment processing will fail if Stripe API is unavailable or API key is invalid

## Health Check

The container includes a built-in health check:

```bash
# Manual health check
curl http://localhost:3000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "web-store"
}
```

## Logging

The application logs are sent to **stdout** in JSON format (ECS/CloudWatch compatible):

```bash
# View logs
docker logs web-store

# Follow logs
docker logs -f web-store
```

**Log Format:** JSON (Winston logger)

## Exposed Ports

- **3000** - HTTP API server (configurable via `PORT` environment variable)

## Container User

The application runs as a **non-root user** (`appuser`) for security.

## Troubleshooting

### Application fails to start

1. **Check database connectivity:**
   ```bash
   docker logs web-store
   ```
   Look for PostgreSQL connection errors.

2. **Check Redis connectivity:**
   Ensure Redis is accessible at the configured `REDIS_URL`.

3. **Check AWS credentials:**
   If using SQS, ensure the container has valid AWS credentials (IAM role or environment variables).

### Database connection errors

- Verify `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` are correct
- Ensure the database is accessible from the container network
- Check database firewall rules and security groups

### Upload failures

- Verify the `/mnt/shared/uploads` volume is mounted and writable
- Check volume permissions (must be writable by `appuser`)

### Payment processing errors

- Verify `STRIPE_API_KEY` is valid and not expired
- Check Stripe API status

## AWS Deployment Recommendations

### Amazon ECS (Elastic Container Service)

1. **Task Definition:**
   - Use Fargate or EC2 launch type
   - Configure secrets via AWS Secrets Manager
   - Mount EFS volume for `/mnt/shared/uploads`
   - Set up Application Load Balancer for port 3000

2. **Service Configuration:**
   - Enable auto-scaling based on CPU/memory
   - Configure health check endpoint: `/health`
   - Set up CloudWatch Logs for log aggregation

### Amazon EKS (Elastic Kubernetes Service)

1. **Deployment:**
   - Use Kubernetes Deployment with multiple replicas
   - Configure PersistentVolumeClaim with EFS storage class
   - Use Kubernetes Secrets or AWS Secrets Manager for credentials

2. **Service:**
   - Expose via LoadBalancer or Ingress
   - Configure liveness and readiness probes on `/health`

## Additional Notes

- The application uses **Node.js 18** (Amazon Linux 2023 default)
- All hardcoded values have been replaced with environment variables
- Logging is configured for container environments (stdout)
- The container follows security best practices (non-root user, minimal base image)

## Support

For issues or questions about containerization, refer to the AWS Transform documentation.
