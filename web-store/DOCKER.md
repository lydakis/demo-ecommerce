# Docker Deployment Guide for web-store

## Overview

The **web-store** is an e-commerce web storefront API built with Express.js. It provides product listings, file upload capabilities, and order processing functionality.

## Container Image

- **Image Name**: `web-store:latest`
- **Base Image**: Amazon Linux 2023
- **Runtime**: Node.js 18
- **Exposed Port**: 3000
- **User**: Non-root user (`appuser`)

## Prerequisites

- Docker installed and running
- PostgreSQL database accessible
- Redis instance accessible
- AWS credentials configured (for SQS access)
- Stripe API account (for payment processing)

## Required Environment Variables

### Database Configuration

| Variable | Description | Required | Example |
|----------|-------------|----------|---------|
| `DB_HOST` | PostgreSQL database hostname | Yes | `prod-db.internal.example.com` |
| `DB_PASSWORD` | Database password for webstore user | Yes | `<use AWS Secrets Manager>` |

**Database Details:**
- Port: 5432
- Database: `ecommerce`
- User: `webstore`

### Payment & Security

| Variable | Description | Required | Example |
|----------|-------------|----------|---------|
| `STRIPE_API_KEY` | Stripe payment gateway API key | Yes | `sk_live_...` |
| `SESSION_SECRET` | Express session secret for cookie signing | Yes | `<random-secure-string>` |

### External Services

| Variable | Description | Required | Example |
|----------|-------------|----------|---------|
| `REDIS_URL` | Redis connection URL for caching | Yes | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | Yes | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Application Configuration

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `PORT` | HTTP server port | No | `3000` |
| `SHARED_UPLOADS_DIR` | Directory for user-uploaded files | No | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory for application cache | No | `/var/app/cache` |

## Volume Mounts

### Persistent Storage (Required for Production)

The application requires persistent storage for user-uploaded files:

```bash
-v /host/uploads:/mnt/shared/uploads
```

**Important Notes:**
- This directory must be shared across all web server instances
- Recommended: Use Amazon EFS or S3 with FUSE mount
- The directory must be writable by UID/GID of `appuser` in the container

### Ephemeral Cache (Optional)

```bash
-v /host/cache:/var/app/cache
```

This is instance-specific and does not need to be shared.

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -v /host/uploads:/mnt/shared/uploads \
  web-store:latest
```

### Production Run with AWS Secrets

For production deployments, use AWS Secrets Manager to inject secrets:

**ECS Task Definition Example:**

```json
{
  "containerDefinitions": [
    {
      "name": "web-store",
      "image": "web-store:latest",
      "portMappings": [
        {
          "containerPort": 3000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DB_HOST",
          "value": "prod-db.internal.example.com"
        },
        {
          "name": "REDIS_URL",
          "value": "redis://redis.internal:6379"
        },
        {
          "name": "WORKER_QUEUE_URL",
          "value": "https://sqs.us-east-1.amazonaws.com/123456789/orders"
        }
      ],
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
      ],
      "mountPoints": [
        {
          "sourceVolume": "efs-uploads",
          "containerPath": "/mnt/shared/uploads"
        }
      ]
    }
  ],
  "volumes": [
    {
      "name": "efs-uploads",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-12345678",
        "transitEncryption": "ENABLED"
      }
    }
  ]
}
```

## Health Check

The container includes a built-in health check that queries the `/health` endpoint:

```bash
curl http://localhost:3000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "web-store"
}
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check endpoint |
| `/` | GET | Homepage / welcome message |
| `/products` | GET | List products (requires database) |
| `/upload` | POST | Upload files (multipart/form-data) |
| `/orders` | POST | Create new order (requires Stripe) |

## Logging

The application uses Winston for structured logging:

- **Format**: JSON with timestamps
- **Output**: stdout/stderr (container-compatible)
- **Level**: INFO

View logs:
```bash
docker logs web-store
```

## Security Recommendations

### 🔒 Secret Management

**CRITICAL**: Never use the default values for secrets in production!

- Use [AWS Secrets Manager](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) for ECS deployments
- Use [AWS Systems Manager Parameter Store](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) for EKS deployments
- Rotate secrets regularly
- Use IAM roles for AWS service authentication (SQS)

### Hardcoded Secrets Detected

The following secrets were found hardcoded in the source code and have been externalized:

- **Database password** (line 13 in server.js)
- **Stripe API key** (line 14 in server.js)
- **Session secret** (line 15 in server.js)

These MUST be provided via environment variables in production.

## Troubleshooting

### Container Fails to Start

1. **Check database connectivity:**
   ```bash
   docker exec web-store nc -zv $DB_HOST 5432
   ```

2. **Check Redis connectivity:**
   ```bash
   docker exec web-store nc -zv redis-host 6379
   ```

3. **Verify environment variables:**
   ```bash
   docker exec web-store env | grep -E 'DB_|STRIPE_|REDIS_'
   ```

### Permission Denied on Uploads

Ensure the upload directory is writable:
```bash
chown -R 999:999 /host/uploads  # UID/GID of appuser
```

### Database Connection Errors

Check logs for PostgreSQL connection errors:
```bash
docker logs web-store 2>&1 | grep -i "database\|postgres"
```

Verify database credentials and network connectivity.

## AWS Deployment

### Amazon ECS

1. Push image to Amazon ECR
2. Create ECS task definition with secrets from Secrets Manager
3. Configure EFS volume for shared uploads
4. Deploy as ECS service with Application Load Balancer

### Amazon EKS

1. Push image to Amazon ECR
2. Create Kubernetes Secret for sensitive values
3. Configure PersistentVolumeClaim with EFS CSI driver
4. Deploy with Kubernetes Deployment and Service

## Performance Considerations

- **File Uploads**: Limited to 50MB per file
- **Database Connection Pool**: Uses pg connection pooling
- **Horizontal Scaling**: Stateless design supports multiple replicas
- **Shared Storage**: Use EFS or S3 for upload directory in multi-instance deployments

## Support

For issues related to:
- **Application code**: Review application logs
- **Container runtime**: Check Docker daemon logs
- **AWS services**: Verify IAM permissions and service quotas
