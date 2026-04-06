# Order Processor - Docker Documentation

## Overview
The **order-processor** is a Python-based background worker service that polls AWS SQS for incoming orders and processes them with database updates and customer notifications.

## Docker Image
- **Image Name**: `order-processor`
- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9
- **User**: `appuser` (non-root)

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor .
```

**Note**: The build context is the repository root, not the `order-processor/` directory.

## Running the Container

### Basic Run Command
```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  order-processor
```

### Full Configuration with All Environment Variables
```bash
docker run --rm \
  -e DB_HOST=prod-db.internal.example.com \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=order_worker \
  -e DB_PASSWORD=your-secure-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.internal.example.com/api/send \
  -e AWS_REGION=us-east-1 \
  order-processor
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (🔐 **SECRET**) | Use AWS Secrets Manager |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret (🔐 **SECRET**) | Use AWS Secrets Manager |
| `QUEUE_URL` | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service endpoint | `https://notifications.internal.example.com/api/send` |

### Optional Variables (with defaults)

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_PORT` | `5432` | PostgreSQL database port |
| `DB_NAME` | `ecommerce` | PostgreSQL database name |
| `DB_USER` | `order_worker` | PostgreSQL username |
| `AWS_REGION` | `us-east-1` | AWS region for SQS client |

## Secret Management

⚠️ **CRITICAL**: This application requires sensitive credentials. **DO NOT** hardcode secrets in environment variables or configuration files.

### Recommended Approach for AWS Deployments

#### For Amazon ECS:
Use [ECS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to inject secrets at runtime:

```json
{
  "containerDefinitions": [{
    "secrets": [
      {
        "name": "DB_PASSWORD",
        "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:db-password"
      },
      {
        "name": "PAYMENT_WEBHOOK_SECRET",
        "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:webhook-secret"
      }
    ]
  }]
}
```

#### For Amazon EKS:
Use [EKS Secrets Manager or KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) with Kubernetes secrets.

## External Service Dependencies

This application requires the following external services to be available:

### 1. PostgreSQL Database (Required for startup)
- **Host**: Configured via `DB_HOST`
- **Port**: 5432 (default)
- **Database**: `ecommerce`
- **Impact if unavailable**: Application will fail when processing orders

### 2. AWS SQS Queue (Required for startup)
- **Queue URL**: Configured via `QUEUE_URL`
- **AWS Credentials**: Required (via IAM role or environment variables)
- **Impact if unavailable**: Application will fail to start (cannot poll queue)

### 3. Notification Service (Optional)
- **Endpoint**: Configured via `NOTIFICATION_SERVICE_URL`
- **Impact if unavailable**: Orders will be processed but notifications will fail (logged as errors)

## AWS Credentials

The application uses boto3 to access AWS SQS. Provide credentials using one of these methods:

1. **IAM Role (Recommended for ECS/EKS)**: Attach an IAM role with SQS permissions to the task/pod
2. **Environment Variables**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
3. **AWS Credentials File**: Mount `~/.aws/credentials`

## Logging

The application logs to **stdout** using Python's standard logging module. All logs are JSON-formatted and compatible with ECS/CloudWatch Logs.

**Log Level**: `INFO` (configurable via Python logging)

## Health Monitoring

This is a long-running worker service with no HTTP endpoints. Monitor health by:
- Checking container logs for successful message processing
- Monitoring SQS queue metrics (messages received/processed)
- Setting up CloudWatch alarms for application errors

## Ports

**None** - This is a background worker service with no exposed ports.

## Troubleshooting

### "Unable to locate credentials" Error
- **Cause**: AWS credentials not configured for boto3
- **Solution**: Ensure IAM role is attached (ECS/EKS) or provide AWS credentials via environment variables

### Database Connection Errors
- **Cause**: PostgreSQL database not accessible or incorrect credentials
- **Solution**: Verify `DB_HOST`, `DB_PORT`, and `DB_PASSWORD` are correct and database is reachable

### Queue Polling Errors
- **Cause**: SQS queue not accessible or incorrect permissions
- **Solution**: Verify `QUEUE_URL` is correct and IAM role has `sqs:ReceiveMessage` and `sqs:DeleteMessage` permissions

## Security Hardcoded Findings

⚠️ **The following hardcoded secrets were detected and replaced with environment variables**:

1. **order-processor/worker.py, line 18**: Database password (DB_PASSWORD)
2. **order-processor/worker.py, line 19**: Payment webhook secret (PAYMENT_WEBHOOK_SECRET)

These values now read from environment variables with backward-compatible defaults. **For production, always override these via secure secret management.**
