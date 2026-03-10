# Order Processor - Docker Documentation

## Overview
The order-processor is a Python-based background worker service that polls an AWS SQS queue for order messages, processes them by updating the PostgreSQL database, and sends customer notifications.

## Docker Image
- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9
- **Application Type**: Background worker (no exposed ports)

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor .
```

**Note**: The Docker build context must be the repository root, not the `order-processor` directory.

## Running the Container

### Basic Run Command
```bash
docker run --rm \
  -e DB_HOST=<database-host> \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=order_worker \
  -e DB_PASSWORD=<database-password> \
  -e QUEUE_URL=<sqs-queue-url> \
  -e AWS_REGION=us-east-1 \
  -e NOTIFICATION_SERVICE_URL=<notification-api-url> \
  -e PAYMENT_WEBHOOK_SECRET=<webhook-secret> \
  order-processor
```

### Running with AWS Credentials
```bash
docker run --rm \
  -e DB_HOST=<database-host> \
  -e DB_PORT=5432 \
  -e DB_NAME=ecommerce \
  -e DB_USER=order_worker \
  -e DB_PASSWORD=<database-password> \
  -e QUEUE_URL=<sqs-queue-url> \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=<your-access-key> \
  -e AWS_SECRET_ACCESS_KEY=<your-secret-key> \
  -e NOTIFICATION_SERVICE_URL=<notification-api-url> \
  -e PAYMENT_WEBHOOK_SECRET=<webhook-secret> \
  order-processor
```

## Required Environment Variables

| Variable | Description | Required | Example |
|----------|-------------|----------|---------|
| `DB_HOST` | PostgreSQL database hostname | Yes | `prod-db.internal.example.com` |
| `DB_PORT` | PostgreSQL database port | No (default: 5432) | `5432` |
| `DB_NAME` | PostgreSQL database name | Yes | `ecommerce` |
| `DB_USER` | PostgreSQL database username | Yes | `order_worker` |
| `DB_PASSWORD` | PostgreSQL database password | Yes (Secret) | `<secure-password>` |
| `QUEUE_URL` | AWS SQS queue URL for order messages | Yes | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `AWS_REGION` | AWS region for SQS client | No (default: us-east-1) | `us-east-1` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service API endpoint | Yes | `https://notifications.internal.example.com/api/send` |
| `PAYMENT_WEBHOOK_SECRET` | Secret key for payment webhook validation | Yes (Secret) | `<webhook-secret>` |

## Secret Management

**⚠️ Important**: Never hardcode secrets in the Dockerfile or pass them as plain text in production.

### Recommended Approaches:

#### For AWS ECS:
Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html):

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
        "valueFrom": "arn:aws:secretsmanager:region:account-id:secret:payment-webhook"
      }
    ]
  }]
}
```

#### For AWS EKS:
Use [AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or [KMS encryption](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html).

## External Dependencies

This service requires the following external dependencies to function:

1. **PostgreSQL Database** (port 5432)
   - Database: `ecommerce`
   - Used for: Order status updates
   - Connection: Configured via `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`

2. **AWS SQS Queue** (HTTPS/443)
   - Used for: Receiving order processing messages
   - Connection: Configured via `QUEUE_URL` and `AWS_REGION`
   - Authentication: Requires AWS credentials (IAM role recommended)

3. **Notification Service API** (HTTPS/443)
   - Used for: Sending customer order confirmation notifications
   - Connection: Configured via `NOTIFICATION_SERVICE_URL`

4. **AWS IAM Credentials**
   - Required for: SQS queue access
   - Recommended: Use IAM roles for ECS tasks or EKS pods instead of access keys

## Application Behavior

- The worker continuously polls the SQS queue with long polling (20 second wait time)
- Processes up to 10 messages per poll
- For each order message:
  1. Updates order status to 'processing' in the database
  2. Sends customer notification via the notification service API
  3. Updates order status to 'completed' in the database
  4. Deletes the message from the SQS queue
- On error, logs the error and continues polling after a 5-second delay
- Logs are sent to stdout for container log aggregation

## Health Monitoring

This is a background worker without an HTTP endpoint. Monitor health by:
- Checking container logs for errors
- Monitoring SQS queue metrics (message age, dead letter queue)
- Monitoring database connection status
- Setting up CloudWatch alarms for application errors

## Troubleshooting

### Container starts but shows credential errors
- Ensure AWS credentials are provided via environment variables or IAM role
- Verify the IAM role/user has permissions for SQS operations

### Database connection errors
- Verify `DB_HOST` is reachable from the container
- Check database credentials are correct
- Ensure PostgreSQL is accepting connections on the specified port
- Verify network security groups/firewall rules allow traffic

### SQS polling errors
- Verify `QUEUE_URL` is correct and the queue exists
- Check AWS region matches the queue region
- Ensure IAM permissions include `sqs:ReceiveMessage`, `sqs:DeleteMessage`

### Notification service errors
- Verify `NOTIFICATION_SERVICE_URL` is reachable
- Check network connectivity to the notification service
- Review notification service logs for API errors

## Container User
The application runs as a non-root user (`appuser`) for security best practices.
