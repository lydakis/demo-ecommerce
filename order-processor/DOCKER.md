# Order Processor - Docker Documentation

## Overview
The **order-processor** is a Python-based background worker service that polls AWS SQS for order messages, processes them by updating a PostgreSQL database, and sends customer notifications.

## Docker Image
- **Image Name**: `order-processor`
- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9
- **User**: Non-root user (`appuser`)

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor .
```

**Note**: The build context must be the repository root, not the `order-processor/` directory.

## Running the Container

### Basic Run Command
```bash
docker run --rm \
  -e DATABASE_HOST=your-db-host \
  -e DATABASE_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.example.com/api/send \
  order-processor
```

### With AWS Credentials (for local testing)
```bash
docker run --rm \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  -e AWS_REGION=us-east-1 \
  -e DATABASE_HOST=your-db-host \
  -e DATABASE_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.example.com/api/send \
  order-processor
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DATABASE_PASSWORD` | PostgreSQL database password | `your-secure-password` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook authentication secret | `whsec_live_...` |
| `SQS_QUEUE_URL` | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service endpoint | `https://notifications.example.com/api/send` |

### Optional Variables (with defaults)

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_PORT` | PostgreSQL database port | `5432` |
| `DATABASE_NAME` | PostgreSQL database name | `ecommerce` |
| `DATABASE_USER` | PostgreSQL database username | `order_worker` |
| `AWS_REGION` | AWS region for SQS client | `us-east-1` |

### Secret Management

⚠️ **Security Warning**: The following environment variables contain sensitive credentials and should be managed securely:

- `DATABASE_PASSWORD` - Database password
- `PAYMENT_WEBHOOK_SECRET` - Payment webhook secret

**Recommended Approach for Production:**

For **Amazon ECS**, use AWS Secrets Manager or Systems Manager Parameter Store:
```json
{
  "secrets": [
    {
      "name": "DATABASE_PASSWORD",
      "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:db-password"
    },
    {
      "name": "PAYMENT_WEBHOOK_SECRET",
      "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:payment-webhook"
    }
  ]
}
```

Documentation: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html

For **Amazon EKS**, use Kubernetes Secrets with AWS Secrets Manager integration:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: order-processor-secrets
type: Opaque
data:
  DATABASE_PASSWORD: <base64-encoded-value>
  PAYMENT_WEBHOOK_SECRET: <base64-encoded-value>
```

Documentation: https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html

## External Dependencies

The application requires the following external services to be available:

### 1. PostgreSQL Database (Required)
- **Host**: Configured via `DATABASE_HOST`
- **Port**: 5432 (default)
- **Database**: `ecommerce`
- **Impact**: Application will crash on startup if database is unreachable

### 2. AWS SQS Queue (Required)
- **Queue URL**: Configured via `SQS_QUEUE_URL`
- **Region**: Configured via `AWS_REGION`
- **IAM Permissions Required**:
  - `sqs:ReceiveMessage`
  - `sqs:DeleteMessage`
- **Impact**: Application will fail to poll for messages if queue is inaccessible

### 3. Notification Service (Required)
- **Endpoint**: Configured via `NOTIFICATION_SERVICE_URL`
- **Protocol**: HTTPS
- **Impact**: Order processing will fail if notification service is unreachable

## AWS IAM Permissions

When running in ECS/EKS, the task/pod IAM role must have the following permissions:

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
      "Resource": "arn:aws:sqs:us-east-1:123456789:orders"
    }
  ]
}
```

## Application Behavior

- **Startup**: Connects to SQS and begins long-polling for messages (20-second wait time)
- **Process Model**: Single long-running process with infinite loop
- **Message Processing**: 
  - Polls up to 10 messages per batch
  - Updates order status to 'processing'
  - Sends customer notification
  - Updates order status to 'completed'
  - Deletes message from queue
- **Error Handling**: Logs errors and retries after 5-second delay
- **Graceful Shutdown**: Not implemented (will need SIGTERM handling for production)

## Logging

- **Output**: stdout/stderr (ECS/EKS compatible)
- **Format**: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Level**: INFO
- **Logger Name**: `order-processor`

## Health Checks

This is a worker service without an HTTP endpoint. For ECS/EKS health checks, consider:

1. **Process-based health check**: Verify the Python process is running
2. **Custom health check script**: Monitor SQS message processing metrics
3. **CloudWatch metrics**: Track message processing rate and errors

## Troubleshooting

### "Unable to locate credentials" Error
- **Cause**: AWS credentials not configured
- **Solution**: 
  - For local testing: Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`
  - For ECS: Attach IAM role to task definition
  - For EKS: Use IAM roles for service accounts (IRSA)

### Database Connection Errors
- **Cause**: Database host unreachable or credentials invalid
- **Solution**: 
  - Verify `DATABASE_HOST` is accessible from container network
  - Check database credentials
  - Ensure database security groups allow connections

### Queue Polling Errors
- **Cause**: SQS queue inaccessible or IAM permissions missing
- **Solution**:
  - Verify `SQS_QUEUE_URL` is correct
  - Check IAM role has required SQS permissions
  - Ensure queue exists in the specified region

## Production Deployment Recommendations

1. **Use IAM roles** instead of access keys for AWS credentials
2. **Store secrets** in AWS Secrets Manager or Parameter Store
3. **Implement graceful shutdown** handling for SIGTERM signals
4. **Add CloudWatch metrics** for monitoring message processing
5. **Configure auto-scaling** based on SQS queue depth
6. **Set up dead-letter queue** for failed message processing
7. **Enable CloudWatch Container Insights** for detailed monitoring
