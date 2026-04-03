# Order Processor - Docker Documentation

## Overview
The `order-processor` is a Python-based background worker service that polls AWS SQS queues and processes e-commerce orders. It connects to a PostgreSQL database and an internal notification service.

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
  -e AWS_REGION=us-east-1 \
  order-processor
```

### With AWS Credentials (for SQS access)
```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  order-processor
```

### Using AWS IAM Roles (Recommended for ECS/EKS)
When running on AWS ECS or EKS, use IAM roles for service accounts instead of hardcoded credentials:

```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e AWS_REGION=us-east-1 \
  order-processor
```

## Required Environment Variables

| Variable | Required | Description | Default Value |
|----------|----------|-------------|---------------|
| `DB_HOST` | ✅ Yes | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | ✅ Yes | PostgreSQL database password | *(hardcoded default - change in production!)* |
| `QUEUE_URL` | ✅ Yes | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | ✅ Yes | Internal notification service endpoint | `https://notifications.internal.example.com/api/send` |

## Optional Environment Variables

| Variable | Description | Default Value |
|----------|-------------|---------------|
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database user | `order_worker` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret | *(hardcoded default)* |
| `AWS_REGION` | AWS region for SQS client | `us-east-1` |

## Secret Management

⚠️ **Security Warning**: This application contains hardcoded secrets in the source code that have been externalized to environment variables. For production deployments, use proper secret management:

### AWS ECS
Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to inject secrets at runtime:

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
        "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:payment-webhook-secret"
      }
    ]
  }]
}
```

### AWS EKS
Use [Secrets Manager or KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) with Kubernetes secrets.

## External Dependencies

The application requires the following external services to be available:

### 1. PostgreSQL Database
- **Host**: Configured via `DB_HOST`
- **Port**: 5432 (default)
- **Database**: `ecommerce`
- **User**: `order_worker`
- **Impact**: Application will fail to process orders if database is unreachable

### 2. AWS SQS Queue
- **Queue URL**: Configured via `QUEUE_URL`
- **Region**: Configured via `AWS_REGION`
- **Permissions Required**: `sqs:ReceiveMessage`, `sqs:DeleteMessage`
- **Impact**: Application will continuously retry if queue is inaccessible

### 3. Notification Service
- **Endpoint**: Configured via `NOTIFICATION_SERVICE_URL`
- **Protocol**: HTTPS
- **Impact**: Order processing will fail if notification service is unreachable

## IAM Permissions Required

When running on AWS (ECS/EKS), the container needs the following IAM permissions:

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
      "Resource": "arn:aws:sqs:*:*:orders"
    }
  ]
}
```

## Logging

The application logs to **stdout** using Python's standard logging module:
- **Format**: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Level**: INFO
- **Logger Name**: `order-processor`

Logs are compatible with AWS CloudWatch Logs when running on ECS/EKS.

## Health Monitoring

This is a long-running worker process without an HTTP health endpoint. Monitor the application using:
- **Container Status**: Ensure the container remains running
- **Log Monitoring**: Watch for continuous "Queue polling error" messages
- **CloudWatch Metrics**: Monitor SQS queue depth and message processing rate

## Troubleshooting

### "Unable to locate credentials" Error
**Cause**: AWS credentials are not configured for SQS access.

**Solution**:
- For local testing: Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` environment variables
- For ECS/EKS: Attach an IAM role with SQS permissions to the task/pod

### Database Connection Errors
**Cause**: PostgreSQL database is unreachable or credentials are incorrect.

**Solution**:
- Verify `DB_HOST` is accessible from the container network
- Check `DB_PASSWORD` is correct
- Ensure database security groups allow connections from the container

### "Queue polling error" Messages
**Cause**: SQS queue is inaccessible or doesn't exist.

**Solution**:
- Verify `QUEUE_URL` is correct
- Check IAM permissions for SQS access
- Ensure the queue exists in the specified region

## Application Behavior

- **Startup**: Logs "Order processor starting up" and begins polling the SQS queue
- **Processing**: Receives messages from SQS, updates order status in the database, sends notifications
- **Error Handling**: Logs errors and retries after 5 seconds on failure
- **Graceful Shutdown**: Not implemented - relies on SIGTERM/SIGKILL from container runtime

## Performance Considerations

- **Polling**: Uses long polling (20 seconds) to reduce API calls
- **Batch Size**: Processes up to 10 messages per poll
- **Concurrency**: Single-threaded - scale horizontally by running multiple containers
- **Database Connections**: Opens a new connection per order (consider connection pooling for production)

## Production Deployment Recommendations

1. **Use IAM Roles**: Never hardcode AWS credentials
2. **Secret Management**: Store `DB_PASSWORD` and `PAYMENT_WEBHOOK_SECRET` in AWS Secrets Manager
3. **Connection Pooling**: Implement database connection pooling for better performance
4. **Graceful Shutdown**: Add signal handlers for SIGTERM to drain in-flight messages
5. **Monitoring**: Set up CloudWatch alarms for error rates and queue depth
6. **Horizontal Scaling**: Run multiple container instances for higher throughput
7. **Network Policies**: Restrict outbound traffic to only required services
