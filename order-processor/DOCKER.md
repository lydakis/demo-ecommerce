# Docker Documentation - order-processor

## Overview

The `order-processor` is a Python-based background worker service that polls AWS SQS for order messages, processes them by updating a PostgreSQL database, and sends customer notifications.

## Building the Docker Image

```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

**Note:** The build context is the repository root, not the `order-processor` directory.

## Running the Container

### Basic Run Command

```bash
docker run --name order-processor \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  order-processor:latest
```

### Environment Variables

#### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (⚠️ **Secret**) | `your-secure-password` |
| `QUEUE_URL` | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service endpoint | `https://notifications.internal.example.com/api/send` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret (⚠️ **Secret**) | `whsec_live_...` |

#### Optional Variables (with defaults)

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database username | `order_worker` |
| `AWS_REGION` | AWS region for SQS client | `us-east-1` |

### AWS Credentials

The application requires AWS credentials to access SQS. Provide credentials using one of these methods:

1. **IAM Role (Recommended for ECS/EKS):**
   - Attach an IAM role with SQS permissions to your ECS task or EKS pod
   - No additional environment variables needed

2. **Environment Variables:**
   ```bash
   -e AWS_ACCESS_KEY_ID=your-access-key \
   -e AWS_SECRET_ACCESS_KEY=your-secret-key
   ```

3. **AWS Credentials File:**
   ```bash
   -v ~/.aws:/home/appuser/.aws:ro
   ```

### Complete Example with All Options

```bash
docker run -d --name order-processor \
  --restart unless-stopped \
  -e DB_HOST=prod-db.internal.example.com \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=order_worker \
  -e DB_PASSWORD=your-secure-password \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.internal.example.com/api/send \
  -e PAYMENT_WEBHOOK_SECRET=whsec_live_your_secret \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  order-processor:latest
```

## External Dependencies

The application requires the following external services to function:

### 1. PostgreSQL Database
- **Required:** Yes
- **Port:** 5432 (default)
- **Database:** `ecommerce`
- **Required Tables:** `orders` (with columns: `id`, `status`)
- **Impact:** Application will fail to process orders if database is unavailable

### 2. AWS SQS Queue
- **Required:** Yes
- **Impact:** Application will fail to start if queue is not accessible
- **Permissions Required:**
  - `sqs:ReceiveMessage`
  - `sqs:DeleteMessage`
  - `sqs:GetQueueAttributes`

### 3. Notification Service
- **Required:** Yes (for order completion)
- **Impact:** Order processing will fail if notification service is unavailable
- **Endpoint:** Configurable via `NOTIFICATION_SERVICE_URL`

## Security Recommendations

### Secret Management

⚠️ **Do NOT hardcode secrets in environment variables or configuration files.**

For production deployments, use secure secret management:

- **AWS ECS:** Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
  ```json
  {
    "secrets": [
      {
        "name": "DB_PASSWORD",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:db-password"
      },
      {
        "name": "PAYMENT_WEBHOOK_SECRET",
        "valueFrom": "arn:aws:secretsmanager:region:account:secret:webhook-secret"
      }
    ]
  }
  ```

- **AWS EKS:** Use [Secrets Manager or KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)
  ```yaml
  apiVersion: v1
  kind: Secret
  metadata:
    name: order-processor-secrets
  type: Opaque
  data:
    db-password: <base64-encoded>
    webhook-secret: <base64-encoded>
  ```

### Secrets Detected in Code

The following secrets were found hardcoded in the source code (now replaced with environment variable reads):

- **File:** `order-processor/worker.py`, **Line 18** - Database password
- **File:** `order-processor/worker.py`, **Line 19** - Payment webhook secret

These default values should be removed from the code in production.

## Logging

- **Output:** All logs are sent to **stdout** (container-friendly)
- **Format:** `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Log Level:** INFO
- **View Logs:** `docker logs order-processor`

## Health Monitoring

This is a long-running worker process without an HTTP endpoint. Monitor health by:

1. **Container Status:** Ensure container is running
   ```bash
   docker ps | grep order-processor
   ```

2. **Log Monitoring:** Check for continuous polling activity
   ```bash
   docker logs -f order-processor
   ```

3. **Expected Log Pattern:**
   - Startup: `Order processor starting up`
   - Polling: `Starting queue poll on <QUEUE_URL>`
   - Processing: `Processing order <order_id>`
   - Completion: `Order <order_id> completed`

## Troubleshooting

### Issue: "Unable to locate credentials"
**Cause:** AWS credentials not configured  
**Solution:** Provide AWS credentials via IAM role, environment variables, or credentials file

### Issue: Database connection errors
**Cause:** Database not accessible or incorrect credentials  
**Solution:** 
- Verify `DB_HOST` is reachable from container
- Check `DB_PASSWORD` is correct
- Ensure database user has necessary permissions

### Issue: SQS queue not found
**Cause:** Incorrect `QUEUE_URL` or insufficient permissions  
**Solution:**
- Verify `QUEUE_URL` is correct
- Ensure AWS credentials have SQS permissions
- Check `AWS_REGION` matches queue region

### Issue: Notification service errors
**Cause:** Notification service not accessible  
**Solution:**
- Verify `NOTIFICATION_SERVICE_URL` is reachable
- Check network connectivity from container

## Container Specifications

- **Base Image:** `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version:** 3.9
- **User:** `appuser` (non-root)
- **Working Directory:** `/app`
- **Exposed Ports:** None (worker service)
- **Entry Point:** `python3 worker.py`

## Deployment Recommendations

### ECS Task Definition Example

```json
{
  "family": "order-processor",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "taskRoleArn": "arn:aws:iam::account:role/order-processor-task-role",
  "executionRoleArn": "arn:aws:iam::account:role/ecs-execution-role",
  "containerDefinitions": [
    {
      "name": "order-processor",
      "image": "order-processor:latest",
      "essential": true,
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/order-processor",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "environment": [
        {"name": "DB_HOST", "value": "prod-db.internal.example.com"},
        {"name": "DB_NAME", "value": "ecommerce"},
        {"name": "DB_USER", "value": "order_worker"},
        {"name": "QUEUE_URL", "value": "https://sqs.us-east-1.amazonaws.com/123456789/orders"},
        {"name": "NOTIFICATION_SERVICE_URL", "value": "https://notifications.internal.example.com/api/send"},
        {"name": "AWS_REGION", "value": "us-east-1"}
      ],
      "secrets": [
        {
          "name": "DB_PASSWORD",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:account:secret:db-password"
        },
        {
          "name": "PAYMENT_WEBHOOK_SECRET",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:account:secret:webhook-secret"
        }
      ]
    }
  ]
}
```

### Required IAM Permissions

**Task Role (for application):**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:GetQueueAttributes"
      ],
      "Resource": "arn:aws:sqs:us-east-1:account:orders"
    }
  ]
}
```

**Execution Role (for ECS):**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-1:account:secret:db-password",
        "arn:aws:secretsmanager:us-east-1:account:secret:webhook-secret"
      ]
    }
  ]
}
```

## Support

For issues or questions, refer to the application source code in the `order-processor/` directory.
