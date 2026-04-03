# Web Store - Docker Deployment Guide

## Overview

This document provides instructions for building and deploying the **web-store** containerized application.

**Application Type**: Node.js Express web server  
**Base Image**: Amazon Linux 2023  
**Exposed Port**: 3000  
**User**: appuser (non-root)

---

## Building the Docker Image

From the repository root directory:

```bash
docker build -f web-store/Dockerfile -t web-store:latest .
```

---

## Running the Container

### Basic Run (Development/Testing)

```bash
docker run -p 3000:3000 \
  -e DB_HOST=your-database-host \
  -e DB_PASSWORD=your-db-password \
  -e STRIPE_API_KEY=your-stripe-key \
  -e SESSION_SECRET=your-session-secret \
  -e REDIS_URL=redis://your-redis-host:6379 \
  web-store:latest
```

### Production Run with All Configuration

```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=prod-db.internal.example.com \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=<secret> \
  -e STRIPE_API_KEY=<secret> \
  -e SESSION_SECRET=<secret> \
  -e REDIS_URL=redis://10.0.1.50:6379 \
  -e WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e PORT=3000 \
  -e LOG_LEVEL=info \
  -e SHARED_UPLOADS_DIR=/mnt/shared/uploads \
  -e CACHE_DIR=/var/app/cache \
  -v /host/uploads:/mnt/shared/uploads \
  web-store:latest
```

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (SECRET) | `<use secrets manager>` |
| `STRIPE_API_KEY` | Stripe payment API key (SECRET) | `sk_live_...` |
| `SESSION_SECRET` | Session signing secret (SECRET) | `<random-string>` |
| `REDIS_URL` | Redis connection URL | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/...` |

### Optional Variables (with defaults)

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `ecommerce` |
| `DB_USER` | Database username | `webstore` |
| `PORT` | HTTP server port | `3000` |
| `LOG_LEVEL` | Winston log level (error, warn, info, debug) | `info` |
| `SHARED_UPLOADS_DIR` | User uploads directory | `/mnt/shared/uploads` |
| `CACHE_DIR` | Application cache directory | `/var/app/cache` |

---

## Persistent Storage

### Shared Uploads Directory

**Path**: `/mnt/shared/uploads`  
**Purpose**: User-uploaded files (product images, documents)  
**Requirements**:
- Must be persistent across container restarts
- Must support concurrent access from multiple container instances
- Recommended: Use AWS EFS or S3 with FUSE mount

**Example with volume mount**:
```bash
docker run -v /efs/uploads:/mnt/shared/uploads web-store:latest
```

### Cache Directory

**Path**: `/var/app/cache`  
**Purpose**: Instance-specific application cache  
**Requirements**: Local ephemeral storage (no sharing needed)

---

## Health Check

The container includes a built-in health check:

**Endpoint**: `GET http://localhost:3000/health`  
**Expected Response**: `{"status":"healthy","service":"web-store"}`  
**Interval**: 30 seconds  
**Timeout**: 3 seconds  
**Start Period**: 5 seconds  
**Retries**: 3

Check container health:
```bash
docker inspect --format='{{.State.Health.Status}}' web-store
```

---

## External Service Dependencies

The application requires the following external services to be available:

### 1. PostgreSQL Database
- **Host**: Configured via `DB_HOST`
- **Port**: 5432 (default)
- **Database**: `ecommerce`
- **Impact**: Application will fail to start if database is unreachable
- **Tables Required**: `products` (and others)

### 2. Redis Cache
- **Host**: Configured via `REDIS_URL`
- **Port**: 6379 (default)
- **Purpose**: Session storage and caching
- **Impact**: Application may start but sessions will not persist

### 3. AWS SQS Queue
- **Queue URL**: Configured via `WORKER_QUEUE_URL`
- **Purpose**: Asynchronous order processing
- **Impact**: Orders cannot be queued for background processing

### 4. Stripe Payment Gateway
- **API Key**: Configured via `STRIPE_API_KEY`
- **Purpose**: Payment processing
- **Impact**: Payment transactions will fail

---

## Security Recommendations

### ⚠️ Hardcoded Secrets Detected

The following secrets were found hardcoded in the original source code and have been externalized to environment variables:

1. **Database password** (`DB_PASSWORD`)
2. **Stripe API key** (`STRIPE_API_KEY`)
3. **Session secret** (`SESSION_SECRET`)

**CRITICAL**: Do NOT use the default values in production. These secrets should be managed using:

#### AWS ECS Deployment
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

#### AWS EKS Deployment
Use [Secrets Manager or KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html):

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

---

## Logging

The application uses Winston logger configured to output JSON-formatted logs to **stdout** for container compatibility.

**View logs**:
```bash
docker logs web-store
```

**Follow logs**:
```bash
docker logs -f web-store
```

**Log format**:
```json
{
  "level": "info",
  "message": "Web store listening on port 3000",
  "timestamp": "2026-04-03T17:53:13.037Z"
}
```

---

## Troubleshooting

### Container fails to start

1. **Check logs**:
   ```bash
   docker logs web-store
   ```

2. **Verify environment variables**:
   ```bash
   docker exec web-store env | grep -E "DB_|STRIPE_|REDIS_"
   ```

3. **Test database connectivity**:
   ```bash
   docker exec web-store node -e "const {Pool}=require('pg'); const p=new Pool({host:process.env.DB_HOST,port:5432,database:'ecommerce',user:'webstore',password:process.env.DB_PASSWORD}); p.query('SELECT 1').then(()=>console.log('OK')).catch(e=>console.error(e));"
   ```

### Database connection errors

**Symptom**: `Failed to fetch products` errors in logs

**Solution**:
- Verify `DB_HOST` is reachable from container network
- Confirm database credentials are correct
- Check PostgreSQL is accepting connections on port 5432
- Verify `products` table exists in the database

### Redis connection errors

**Symptom**: Session-related errors

**Solution**:
- Verify `REDIS_URL` is correct and reachable
- Check Redis is running and accepting connections
- Test connectivity: `redis-cli -h <host> -p 6379 ping`

### File upload errors

**Symptom**: Upload endpoint returns errors

**Solution**:
- Verify `/mnt/shared/uploads` directory exists and is writable
- Check volume mount is configured correctly
- Ensure sufficient disk space is available

---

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
      "image": "<account-id>.dkr.ecr.<region>.amazonaws.com/web-store:latest",
      "portMappings": [
        {
          "containerPort": 3000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "DB_HOST", "value": "prod-db.internal.example.com"},
        {"name": "DB_PORT", "value": "5432"},
        {"name": "DB_NAME", "value": "ecommerce"},
        {"name": "DB_USER", "value": "webstore"},
        {"name": "REDIS_URL", "value": "redis://redis.internal:6379"},
        {"name": "WORKER_QUEUE_URL", "value": "https://sqs.us-east-1.amazonaws.com/123456789/orders"},
        {"name": "LOG_LEVEL", "value": "info"}
      ],
      "secrets": [
        {"name": "DB_PASSWORD", "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789:secret:db-password"},
        {"name": "STRIPE_API_KEY", "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789:secret:stripe-key"},
        {"name": "SESSION_SECRET", "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789:secret:session-secret"}
      ],
      "mountPoints": [
        {
          "sourceVolume": "efs-uploads",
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
        "command": ["CMD-SHELL", "node -e \"require('http').get('http://localhost:3000/health', (r) => { process.exit(r.statusCode === 200 ? 0 : 1); }).on('error', () => process.exit(1));\""],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 10
      }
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

### EKS Deployment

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
        image: <account-id>.dkr.ecr.<region>.amazonaws.com/web-store:latest
        ports:
        - containerPort: 3000
        env:
        - name: DB_HOST
          value: "prod-db.internal.example.com"
        - name: DB_PORT
          value: "5432"
        - name: DB_NAME
          value: "ecommerce"
        - name: DB_USER
          value: "webstore"
        - name: REDIS_URL
          value: "redis://redis.default.svc.cluster.local:6379"
        - name: WORKER_QUEUE_URL
          value: "https://sqs.us-east-1.amazonaws.com/123456789/orders"
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: web-store-secrets
              key: db-password
        - name: STRIPE_API_KEY
          valueFrom:
            secretKeyRef:
              name: web-store-secrets
              key: stripe-api-key
        - name: SESSION_SECRET
          valueFrom:
            secretKeyRef:
              name: web-store-secrets
              key: session-secret
        volumeMounts:
        - name: uploads
          mountPath: /mnt/shared/uploads
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 5
          periodSeconds: 10
      volumes:
      - name: uploads
        persistentVolumeClaim:
          claimName: efs-uploads-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: web-store
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 3000
  selector:
    app: web-store
```

---

## Additional Notes

- **Node.js Version**: 18.20.8 (Amazon Linux 2023 default)
- **Package Manager**: npm 10.8.2
- **Production Dependencies**: 142 packages installed
- **Image Size**: Optimized for production (no dev dependencies)
- **Security**: Runs as non-root user `appuser`
- **Multi-instance**: Supports horizontal scaling with shared EFS storage

---

## Support

For issues or questions about this containerized application, refer to:
- Application logs: `docker logs web-store`
- Health endpoint: `http://localhost:3000/health`
- AWS ECS documentation: https://docs.aws.amazon.com/ecs/
- AWS EKS documentation: https://docs.aws.amazon.com/eks/
