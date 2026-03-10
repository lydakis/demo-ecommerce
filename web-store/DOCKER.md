# Web Store Docker Container

## Overview
This document provides instructions for building and running the **web-store** containerized application - an e-commerce web storefront API built with Node.js and Express.

## Application Details
- **Language:** Node.js 18
- **Framework:** Express.js
- **Port:** 3000 (configurable via PORT environment variable)
- **Base Image:** public.ecr.aws/amazonlinux/amazonlinux:2023
- **User:** appuser (non-root)

## Prerequisites
- Docker installed and running
- Access to required external services (PostgreSQL, Redis, AWS SQS)
- AWS credentials configured (for SQS access)

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

**Note:** The build context is the repository root, not the web-store directory.

## Required Environment Variables

The following environment variables **must** be configured before running the container:

### Database Configuration
- `DB_HOST` - PostgreSQL database hostname (e.g., prod-db.internal.example.com)
- `DB_PORT` - PostgreSQL database port (default: 5432)
- `DB_NAME` - PostgreSQL database name (e.g., ecommerce)
- `DB_USER` - PostgreSQL database username (e.g., webstore)
- `DB_PASSWORD` - PostgreSQL database password (**SECRET**)

### Redis Configuration
- `REDIS_URL` - Redis connection URL (format: redis://host:port, e.g., redis://10.0.1.50:6379)

### Payment Processing
- `STRIPE_API_KEY` - Stripe payment processing API key (**SECRET**)

### Session Management
- `SESSION_SECRET` - Secret key for session management and cookie signing (**SECRET**)

### AWS Integration
- `WORKER_QUEUE_URL` - AWS SQS queue URL for order processing (e.g., https://sqs.us-east-1.amazonaws.com/123456789/orders)
- `AWS_REGION` - AWS region for SQS access (optional, defaults to SDK configuration)

### Optional Configuration
- `PORT` - HTTP server port (default: 3000)
- `SHARED_UPLOADS_DIR` - Directory path for shared file uploads (default: /mnt/shared/uploads)
- `CACHE_DIR` - Directory path for local cache (default: /var/app/cache)

## Secret Management

**⚠️ IMPORTANT:** Never hardcode secrets in the Dockerfile or pass them as plain text.

For production deployments on AWS:
- **ECS:** Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to inject secrets as environment variables
- **EKS:** Use [AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or KMS encryption for secret management

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=your-db-host \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-db-password \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e WORKER_QUEUE_URL=your-sqs-queue-url \
  -e AWS_REGION=us-east-1 \
  web-store:latest
```

### With Persistent Storage

For production deployments requiring persistent file uploads:

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -v /host/path/uploads:/mnt/shared/uploads \
  -e DB_HOST=your-db-host \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-db-password \
  -e REDIS_URL=redis://your-redis-host:6379 \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e WORKER_QUEUE_URL=your-sqs-queue-url \
  -e AWS_REGION=us-east-1 \
  web-store:latest
```

### With AWS IAM Role (ECS)

When running on ECS, attach an IAM role with SQS permissions instead of using AWS credentials:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "sqs:SendMessage",
        "sqs:GetQueueUrl"
      ],
      "Resource": "arn:aws:sqs:us-east-1:123456789:orders"
    }
  ]
}
```

## Volume Mounts

### Persistent Storage (Required for Production)
- **Path:** `/mnt/shared/uploads`
- **Purpose:** User-uploaded files (product images, documents)
- **Access Mode:** Read-Write
- **Concurrent Access:** Yes (must be shared across multiple container instances)
- **Recommendation:** Use Amazon EFS or similar network file system

### Local Cache (Optional)
- **Path:** `/var/app/cache`
- **Purpose:** Instance-specific temporary cache data
- **Access Mode:** Read-Write
- **Concurrent Access:** No (instance-specific)
- **Recommendation:** Use ephemeral storage or local volumes

## Health Check

The container includes a built-in health check that queries the `/health` endpoint:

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

## API Endpoints

- `GET /health` - Health check endpoint
- `GET /` - Welcome message
- `GET /products` - List products (requires database)
- `POST /upload` - Upload files (requires shared storage)
- `POST /orders` - Create orders (requires database, SQS, Stripe)

## Logging

The application logs to stdout/stderr for container compatibility. Logs can be viewed using:

```bash
docker logs web-store
```

For production deployments:
- **ECS:** Logs are automatically sent to CloudWatch Logs
- **EKS:** Configure FluentBit or similar log aggregation

## External Dependencies

The application requires the following external services to be available:

1. **PostgreSQL Database** (port 5432)
   - Database: ecommerce
   - Tables: products, orders (must be pre-created)

2. **Redis Cache** (port 6379)
   - Used for session storage and caching

3. **AWS SQS Queue**
   - Used for asynchronous order processing
   - Requires IAM permissions or AWS credentials

4. **Stripe API**
   - Payment processing service
   - Requires valid API key

## Troubleshooting

### Container fails to start
- Check that all required environment variables are set
- Verify external services (PostgreSQL, Redis) are accessible
- Review logs: `docker logs web-store`

### Database connection errors
- Verify DB_HOST, DB_PORT, DB_NAME, DB_USER, and DB_PASSWORD are correct
- Ensure PostgreSQL is accessible from the container network
- Check firewall rules and security groups

### Redis connection errors
- Verify REDIS_URL format: `redis://host:port`
- Ensure Redis is accessible from the container network

### SQS access errors
- Verify AWS credentials or IAM role permissions
- Check WORKER_QUEUE_URL is correct
- Ensure AWS_REGION matches the queue region

### File upload errors
- Verify `/mnt/shared/uploads` volume is mounted
- Check directory permissions (must be writable by appuser)
- For multi-instance deployments, use shared storage (EFS)

## Security Considerations

1. **Non-root User:** Container runs as `appuser` (non-root) for security
2. **Secret Management:** Use AWS Secrets Manager for production secrets
3. **Network Security:** Restrict container network access to required services only
4. **Image Scanning:** Scan the image for vulnerabilities before deployment
5. **HTTPS:** Use a load balancer or reverse proxy to terminate TLS/SSL

## Production Deployment Recommendations

### Amazon ECS
```yaml
# ECS Task Definition snippet
containerDefinitions:
  - name: web-store
    image: <account-id>.dkr.ecr.<region>.amazonaws.com/web-store:latest
    portMappings:
      - containerPort: 3000
        protocol: tcp
    secrets:
      - name: DB_PASSWORD
        valueFrom: arn:aws:secretsmanager:region:account:secret:db-password
      - name: STRIPE_API_KEY
        valueFrom: arn:aws:secretsmanager:region:account:secret:stripe-key
      - name: SESSION_SECRET
        valueFrom: arn:aws:secretsmanager:region:account:secret:session-secret
    environment:
      - name: DB_HOST
        value: prod-db.internal.example.com
      - name: DB_PORT
        value: "5432"
      - name: DB_NAME
        value: ecommerce
      - name: DB_USER
        value: webstore
      - name: REDIS_URL
        value: redis://redis.internal:6379
      - name: WORKER_QUEUE_URL
        value: https://sqs.us-east-1.amazonaws.com/123456789/orders
      - name: AWS_REGION
        value: us-east-1
    mountPoints:
      - sourceVolume: efs-uploads
        containerPath: /mnt/shared/uploads
    healthCheck:
      command:
        - CMD-SHELL
        - node -e "require('http').get('http://localhost:3000/health', (r) => process.exit(r.statusCode === 200 ? 0 : 1)).on('error', () => process.exit(1))"
      interval: 30
      timeout: 5
      retries: 3
      startPeriod: 60
volumes:
  - name: efs-uploads
    efsVolumeConfiguration:
      fileSystemId: fs-12345678
      transitEncryption: ENABLED
```

### Amazon EKS
```yaml
# Kubernetes Deployment snippet
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-store
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: web-store
        image: <account-id>.dkr.ecr.<region>.amazonaws.com/web-store:latest
        ports:
        - containerPort: 3000
        env:
        - name: DB_HOST
          value: prod-db.internal.example.com
        - name: DB_PORT
          value: "5432"
        - name: DB_NAME
          value: ecommerce
        - name: DB_USER
          value: webstore
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: password
        - name: REDIS_URL
          value: redis://redis.internal:6379
        - name: STRIPE_API_KEY
          valueFrom:
            secretKeyRef:
              name: stripe-credentials
              key: api-key
        - name: SESSION_SECRET
          valueFrom:
            secretKeyRef:
              name: session-credentials
              key: secret
        - name: WORKER_QUEUE_URL
          value: https://sqs.us-east-1.amazonaws.com/123456789/orders
        - name: AWS_REGION
          value: us-east-1
        volumeMounts:
        - name: efs-uploads
          mountPath: /mnt/shared/uploads
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 10
          periodSeconds: 10
      volumes:
      - name: efs-uploads
        persistentVolumeClaim:
          claimName: efs-uploads-pvc
```

## Monitoring

Recommended metrics to monitor:
- Container CPU and memory usage
- HTTP request rate and latency
- Database connection pool status
- Redis connection status
- SQS queue depth
- Error rates and 5xx responses

## Support

For issues or questions related to containerization, refer to the AWS Transform documentation.
