# Docker Instructions for web-store

## Overview
This document provides instructions for building and running the **web-store** application in a Docker container.

**Service**: E-commerce web storefront REST API  
**Language**: Node.js 18  
**Framework**: Express.js  
**Port**: 3000 (configurable via `PORT` environment variable)

---

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

---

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
  -e DB_PASSWORD=your-database-password \
  -e STRIPE_API_KEY=your-stripe-api-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue-name \
  -v /path/to/uploads:/mnt/shared/uploads \
  web-store:latest
```

---

## Environment Variables

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | Database password for webstore user | `your-secure-password` |
| `STRIPE_API_KEY` | Stripe payment API key | `sk_live_...` |
| `SESSION_SECRET` | Express session encryption secret | `your-random-secret-string` |
| `REDIS_URL` | Redis connection URL | `redis://redis-host:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | HTTP server port | `3000` |
| `LOG_LEVEL` | Winston logging level (info, debug, error, warn) | `info` |
| `SHARED_UPLOADS_DIR` | Directory path for user uploaded files | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory path for application cache | `/var/app/cache` |

---

## Volume Mounts

### Persistent Storage (Required for Production)

**User Uploads Directory:**
```bash
-v /path/to/uploads:/mnt/shared/uploads
```

- **Purpose**: Store user uploaded files
- **Access Mode**: Read-Write
- **Persistence**: Required (must survive container restarts)
- **Concurrent Access**: Yes (must be shared across multiple container instances)
- **Recommendation**: Use EFS (Elastic File System) or similar shared storage solution for multi-instance deployments

---

## External Service Dependencies

⚠️ **The application requires the following external services to function properly:**

1. **PostgreSQL Database**
   - Host: Configured via `DB_HOST`
   - Port: 5432
   - Database: `ecommerce`
   - User: `webstore`
   - Purpose: Product catalog and order storage

2. **Redis**
   - Host: Configured via `REDIS_URL`
   - Port: 6379
   - Purpose: Caching and session storage

3. **AWS SQS**
   - Queue URL: Configured via `WORKER_QUEUE_URL`
   - Purpose: Order processing queue
   - Requires: AWS credentials (via IAM role or environment variables)

4. **Stripe API**
   - API Key: Configured via `STRIPE_API_KEY`
   - Purpose: Payment processing

**Note**: The application will start without these services but will fail when attempting to use features that depend on them (e.g., fetching products, processing orders).

---

## Health Check

The container includes a built-in health check:

- **Endpoint**: `http://localhost:3000/health`
- **Interval**: 30 seconds
- **Timeout**: 3 seconds
- **Start Period**: 5 seconds
- **Retries**: 3

Check container health:
```bash
docker ps
# Look for "healthy" status
```

Manual health check:
```bash
curl http://localhost:3000/health
# Expected response: {"status":"healthy","service":"web-store"}
```

---

## Viewing Logs

```bash
docker logs web-store

# Follow logs in real-time
docker logs -f web-store
```

Logs are output in JSON format with timestamps for easy parsing and monitoring.

---

## Stopping and Removing the Container

```bash
# Stop the container
docker stop web-store

# Remove the container
docker rm web-store
```

---

## Security Recommendations

### Secret Management

🔒 **Never hardcode secrets in the Dockerfile or pass them as plain text in production.**

For production deployments, use:

- **AWS ECS**: [Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **AWS EKS**: [Kubernetes Secrets with AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or KMS encryption

### Hardcoded Secrets Warning

⚠️ The source code previously contained hardcoded credentials that have been replaced with environment variable reads. Ensure you:
1. Never commit secrets to version control
2. Use secret management services in production
3. Rotate credentials regularly
4. Use IAM roles for AWS service access when possible

---

## Troubleshooting

### Container Exits Immediately

Check logs for errors:
```bash
docker logs web-store
```

### Database Connection Errors

Ensure:
- PostgreSQL is accessible from the container
- `DB_HOST` and `DB_PASSWORD` are correctly set
- Network connectivity allows access to port 5432

### Redis Connection Errors

Ensure:
- Redis is accessible from the container
- `REDIS_URL` is correctly formatted
- Network connectivity allows access to Redis port

### File Upload Errors

Ensure:
- Volume mount for `/mnt/shared/uploads` is configured
- The mounted directory has proper permissions
- Sufficient disk space is available

---

## Multi-Instance Deployment

For production deployments with multiple container instances:

1. **Use shared storage** for `/mnt/shared/uploads` (e.g., AWS EFS)
2. **Configure session storage** to use Redis (already configured via `REDIS_URL`)
3. **Use a load balancer** to distribute traffic across instances
4. **Ensure database connection pooling** is properly configured

---

## AWS Deployment Recommendations

### ECS (Elastic Container Service)

- Use ECS task definitions to configure environment variables
- Mount EFS volumes for shared uploads
- Use Secrets Manager for sensitive credentials
- Configure Application Load Balancer for traffic distribution

### EKS (Elastic Kubernetes Service)

- Use Kubernetes Secrets or AWS Secrets Manager
- Configure PersistentVolumeClaims with EFS CSI driver
- Use Ingress controllers for routing
- Implement horizontal pod autoscaling

---

## Additional Notes

- The application runs as a non-root user (`appuser`) for security
- Node.js version: 18.x (Amazon Linux 2023 default)
- The container uses Amazon Linux 2023 as the base image
- Logging is configured to output to stdout/stderr for container compatibility
