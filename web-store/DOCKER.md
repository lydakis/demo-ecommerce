# Web Store - Docker Container Documentation

## Overview
This document provides instructions for building and running the **web-store** containerized application.

**Application Type**: Express.js Web API  
**Base Image**: Amazon Linux 2023  
**Runtime**: Node.js 18  
**Default Port**: 3000

## Build Instructions

### Build the Docker Image
```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

**Note**: The build context is the repository root, not the `web-store/` directory.

## Run Instructions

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
  web-store:latest
```

### Run with All Environment Variables
```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e PORT=3000 \
  -e DB_HOST=prod-db.internal.example.com \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-secure-password \
  -e STRIPE_API_KEY=sk_live_your_stripe_key \
  -e SESSION_SECRET=your-secure-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e SHARED_UPLOADS_DIR=/mnt/shared/uploads \
  -e CACHE_DIR=/var/app/cache \
  -v /host/path/uploads:/mnt/shared/uploads \
  web-store:latest
```

### Run with Docker Compose
```yaml
version: '3.8'
services:
  web-store:
    image: web-store:latest
    ports:
      - "3000:3000"
    environment:
      - DB_HOST=postgres
      - DB_PORT=5432
      - DB_NAME=ecommerce
      - DB_USER=webstore
      - DB_PASSWORD=secure_password
      - STRIPE_API_KEY=sk_test_your_key
      - SESSION_SECRET=your_session_secret
      - REDIS_URL=redis://redis:6379
      - WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders
    volumes:
      - uploads:/mnt/shared/uploads
    depends_on:
      - postgres
      - redis

volumes:
  uploads:
```

## Environment Variables

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (🔐 Secret) | `your-secure-password` |
| `STRIPE_API_KEY` | Stripe payment API key (🔐 Secret) | `sk_live_abc123def456` |
| `SESSION_SECRET` | Express session secret (🔐 Secret) | `your-secure-session-secret` |
| `REDIS_URL` | Redis connection URL | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | HTTP server port | `3000` |
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database username | `webstore` |
| `SHARED_UPLOADS_DIR` | Directory for shared file uploads | `/mnt/shared/uploads` |
| `CACHE_DIR` | Directory for local cache | `/var/app/cache` |

## Secret Management

⚠️ **Security Warning**: The following secrets were found hardcoded in the source code and have been replaced with environment variables:

- **web-store/server.js, line 15**: Database password (now reads from `DB_PASSWORD`)
- **web-store/server.js, line 16**: Stripe API key (now reads from `STRIPE_API_KEY`)
- **web-store/server.js, line 17**: Session secret (now reads from `SESSION_SECRET`)

### Recommended Secret Management for Production

**For AWS ECS deployments**, use AWS Secrets Manager or Systems Manager Parameter Store:
- [ECS Secrets Documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)

**For AWS EKS deployments**, use Secrets Manager or KMS encryption:
- [EKS Security Documentation](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

Example ECS task definition with Secrets Manager:
```json
{
  "containerDefinitions": [{
    "name": "web-store",
    "image": "web-store:latest",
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

## External Service Dependencies

This application requires the following external services to function properly:

### 1. PostgreSQL Database (Required)
- **Port**: 5432
- **Database**: ecommerce
- **User**: webstore
- **Description**: Main database for products and orders
- The application will fail to start if the database is not accessible

### 2. Redis (Required)
- **Port**: 6379
- **Description**: Caching and session storage
- The application will fail to start if Redis is not accessible

### 3. AWS SQS Queue (Required)
- **Description**: Message queue for order processing
- Requires AWS credentials (IAM role or access keys)

### 4. Stripe Payment API (Required)
- **Description**: Payment processing service
- Requires valid Stripe API key

## Persistent Storage

### Shared Upload Storage
- **Path**: `/mnt/shared/uploads` (configurable via `SHARED_UPLOADS_DIR`)
- **Purpose**: User-uploaded files
- **Access Mode**: Read-Write
- **Persistence**: Required (files must survive container restarts)
- **Concurrent Access**: Yes (multiple instances need access)
- **Recommendation**: Use AWS EFS for multi-instance deployments

Example EFS mount:
```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -v /mnt/efs/uploads:/mnt/shared/uploads \
  web-store:latest
```

### Local Cache Storage
- **Path**: `/var/app/cache` (configurable via `CACHE_DIR`)
- **Purpose**: Instance-specific cache
- **Access Mode**: Read-Write
- **Persistence**: Optional (ephemeral storage is acceptable)

## Health Check

The container includes a built-in health check that queries the `/health` endpoint:

```bash
# Check container health status
docker inspect --format='{{.State.Health.Status}}' web-store

# View health check logs
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' web-store
```

Manual health check:
```bash
curl http://localhost:3000/health
# Expected response: {"status":"healthy","service":"web-store"}
```

## Exposed Ports

| Port | Description |
|------|-------------|
| 3000 | HTTP API port (configurable via `PORT` env var) |

## Logging

The application logs to **stdout** in JSON format, making it compatible with container logging drivers:

```bash
# View logs
docker logs web-store

# Follow logs
docker logs -f web-store

# View last 100 lines
docker logs --tail 100 web-store
```

## Troubleshooting

### Container fails to start
1. Check if all required environment variables are set
2. Verify database connectivity: `docker exec web-store nc -zv $DB_HOST 5432`
3. Verify Redis connectivity: `docker exec web-store nc -zv redis-host 6379`
4. Check logs: `docker logs web-store`

### Database connection errors
- Ensure PostgreSQL is running and accessible
- Verify database credentials are correct
- Check network connectivity between containers

### Redis connection errors
- Ensure Redis is running and accessible
- Verify Redis URL format: `redis://host:port`

### File upload errors
- Ensure `/mnt/shared/uploads` directory exists and is writable
- Check volume mount permissions
- For EFS: Verify EFS mount is successful

### AWS SQS errors
- Ensure AWS credentials are configured (IAM role or access keys)
- Verify SQS queue URL is correct
- Check IAM permissions for SQS access

## Security Considerations

1. **Run as non-root user**: The container runs as `appuser` (non-root)
2. **Secret management**: Use AWS Secrets Manager for production secrets
3. **Network security**: Use security groups to restrict access
4. **Image scanning**: Scan the image for vulnerabilities before deployment
5. **Regular updates**: Keep base image and dependencies updated

## AWS Deployment

### Amazon ECS
```bash
# Push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker tag web-store:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/web-store:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/web-store:latest
```

### Amazon EKS
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-store
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web-store
  template:
    metadata:
      labels:
        app: web-store
    spec:
      containers:
      - name: web-store
        image: <account-id>.dkr.ecr.us-east-1.amazonaws.com/web-store:latest
        ports:
        - containerPort: 3000
        env:
        - name: DB_HOST
          value: "postgres-service"
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: password
        volumeMounts:
        - name: uploads
          mountPath: /mnt/shared/uploads
      volumes:
      - name: uploads
        persistentVolumeClaim:
          claimName: efs-uploads-pvc
```

## Additional Resources

- [Amazon ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [Amazon EKS Documentation](https://docs.aws.amazon.com/eks/)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/)
- [Amazon EFS Documentation](https://docs.aws.amazon.com/efs/)
