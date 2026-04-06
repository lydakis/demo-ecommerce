# Docker Container Guide: web-store

## Overview
Express.js e-commerce web application with file uploads, database integration, and payment processing.

## Container Image
- **Image Name**: `web-store`
- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Runtime**: Node.js 18
- **Exposed Port**: 3000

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
  -e WORKER_QUEUE_URL=https://sqs.region.amazonaws.com/account/queue \
  -v /path/to/uploads:/mnt/shared/uploads \
  web-store
```

### With All Configuration Options
```bash
docker run -d \
  --name web-store \
  -p 3000:3000 \
  -e DB_HOST=prod-db.internal.example.com \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=webstore \
  -e DB_PASSWORD=your-secure-password \
  -e STRIPE_API_KEY=sk_live_your_stripe_key \
  -e SESSION_SECRET=your-random-session-secret \
  -e REDIS_URL=redis://10.0.1.50:6379 \
  -e WORKER_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e PORT=3000 \
  -e SHARED_UPLOADS_DIR=/mnt/shared/uploads \
  -e CACHE_DIR=/var/app/cache \
  -v /mnt/efs/uploads:/mnt/shared/uploads \
  web-store
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (🔐 Secret) | `your-secure-password` |
| `STRIPE_API_KEY` | Stripe payment processing API key (🔐 Secret) | `sk_live_abc123def456ghi789` |
| `SESSION_SECRET` | Express session secret for cookie signing (🔐 Secret) | `keyboard-cat-session-secret-xyz` |
| `REDIS_URL` | Redis connection URL for caching and session storage | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order processing messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |

### Optional Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_PORT` | `5432` | PostgreSQL database port |
| `DB_NAME` | `ecommerce` | PostgreSQL database name |
| `DB_USER` | `webstore` | PostgreSQL database username |
| `PORT` | `3000` | HTTP server port |
| `SHARED_UPLOADS_DIR` | `/mnt/shared/uploads` | Directory path for user file uploads (requires shared storage across instances) |
| `CACHE_DIR` | `/var/app/cache` | Directory path for application cache (instance-specific) |

## Volume Mounts

### Persistent Storage (Required)
- **Path**: `/mnt/shared/uploads`
- **Purpose**: User uploaded files (product images, documents)
- **Access Mode**: Read-Write
- **Persistence**: Required - Files must survive container restarts and be accessible across multiple web server instances
- **Recommendation**: Use Amazon EFS or similar shared filesystem

Example with EFS:
```bash
docker run -d \
  -v /mnt/efs/uploads:/mnt/shared/uploads \
  web-store
```

## External Service Dependencies

⚠️ **The application requires the following external services to function:**

1. **PostgreSQL Database** (port 5432)
   - Database: `ecommerce`
   - User: `webstore`
   - Impact if unavailable: Application will fail to start

2. **Redis** (port 6379)
   - Used for: Caching and session storage
   - Impact if unavailable: Application will fail to start

3. **AWS SQS Queue**
   - Used for: Order processing message queue
   - Impact if unavailable: Order submission will fail

4. **Stripe API**
   - Used for: Payment processing
   - Impact if unavailable: Payment processing will fail

## Health Check

The container includes a built-in health check:
- **Endpoint**: `http://localhost:3000/health`
- **Interval**: 30 seconds
- **Timeout**: 3 seconds
- **Start Period**: 5 seconds
- **Retries**: 3

Manual health check:
```bash
curl http://localhost:3000/health
```

Expected response:
```json
{"status":"healthy","service":"web-store"}
```

## Logging

The application logs to **stdout/stderr** in JSON format, compatible with ECS and CloudWatch Logs.

View logs:
```bash
docker logs web-store
```

Follow logs:
```bash
docker logs -f web-store
```

## Security Recommendations

### Secret Management

⚠️ **CRITICAL**: Do not use default values for secrets in production!

**For ECS deployments**, use AWS Secrets Manager:
- [ECS Secrets Manager Integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)

**For EKS deployments**, use Secrets Manager or KMS:
- [EKS Security Best Practices](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

Example ECS task definition with Secrets Manager:
```json
{
  "containerDefinitions": [{
    "name": "web-store",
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

### AWS Credentials

For AWS SQS access, the container needs AWS credentials. Use IAM roles:
- **ECS**: Attach an IAM task role with SQS permissions
- **EKS**: Use IAM Roles for Service Accounts (IRSA)

## Troubleshooting

### Container won't start
1. Check database connectivity: `telnet $DB_HOST 5432`
2. Check Redis connectivity: `telnet $REDIS_HOST 6379`
3. Verify all required environment variables are set
4. Check logs: `docker logs web-store`

### Database connection errors
- Verify `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`
- Ensure database is accessible from the container network
- Check database firewall rules

### Redis connection errors
- Verify `REDIS_URL` format: `redis://host:port`
- Ensure Redis is accessible from the container network

### File upload errors
- Verify `/mnt/shared/uploads` volume is mounted
- Check directory permissions (should be writable by appuser)
- For multi-instance deployments, ensure shared storage (EFS) is used

### Payment processing errors
- Verify `STRIPE_API_KEY` is correct and active
- Check Stripe API status

## Port Mapping

The application listens on port **3000** by default (configurable via `PORT` environment variable).

Map to different host port:
```bash
docker run -p 8080:3000 web-store  # Access via http://localhost:8080
```

## Stopping the Container

```bash
docker stop web-store
docker rm web-store
```

## Building from Source

If you need to rebuild the image:

```bash
# From the repository root
docker build -f web-store/Dockerfile -t web-store .
```

Note: The build context is the repository root, not the `web-store` directory.

## Multi-Instance Deployment

For high availability, deploy multiple instances behind a load balancer:

1. **Shared Storage**: Use Amazon EFS for `/mnt/shared/uploads`
2. **Session Storage**: Configure Redis for session persistence
3. **Load Balancer**: Use ALB or NLB to distribute traffic
4. **Health Checks**: Configure load balancer to use `/health` endpoint

## Additional Notes

- The container runs as non-root user `appuser` (UID/GID assigned by system)
- Node.js version: 18.x (Amazon Linux 2023 default)
- All logs are sent to stdout/stderr for container-native logging
- The application is stateless except for uploaded files (requires shared storage)
