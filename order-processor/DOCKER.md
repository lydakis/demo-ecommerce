# Order Processor - Docker Documentation

## Overview
This is a Python-based background worker that processes orders from an AWS SQS queue. It updates order status in PostgreSQL and sends notifications via an external service.

## Application Type
Background worker / Queue consumer

## Base Image
- **Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9

## Build Instructions

### Build the Docker Image
```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

**Note**: The build context is the repository root, not the `order-processor/` directory.

## Run Instructions

### Basic Run Command
```bash
docker run -d \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/account-id/queue-name \
  -e NOTIFICATION_SERVICE_URL=https://your-notification-service/api/send \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  order-processor:latest
```

### Run with AWS IAM Role (Recommended for ECS/EKS)
```bash
docker run -d \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/account-id/queue-name \
  -e NOTIFICATION_SERVICE_URL=https://your-notification-service/api/send \
  order-processor:latest
```

**Note**: When running in ECS or EKS, AWS credentials are automatically provided via IAM roles. Do not pass AWS_ACCESS_KEY_ID or AWS_SECRET_ACCESS_KEY.

## Required Environment Variables

| Variable | Description | Example | Required |
|----------|-------------|---------|----------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` | Yes |
| `DB_PASSWORD` | PostgreSQL database password for `order_worker` user | `your-secure-password` | Yes |
| `PAYMENT_WEBHOOK_SECRET` | Webhook secret for validating payment notifications | `whsec_live_...` | Yes |
| `QUEUE_URL` | AWS SQS queue URL for receiving order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` | Yes |
| `NOTIFICATION_SERVICE_URL` | Internal notification service API endpoint | `https://notifications.internal.example.com/api/send` | Yes |
| `AWS_REGION` | AWS region for SQS client | `us-east-1` | No (defaults to us-east-1) |

## Database Configuration
- **Database**: PostgreSQL
- **Database Name**: `ecommerce`
- **Database User**: `order_worker`
- **Database Port**: 5432 (default)

The application expects the following database schema:
- Table: `orders`
- Columns: `id`, `status`, and other order-related fields

## AWS Services
- **SQS**: Polls for order messages from the configured queue
- **IAM**: Requires permissions for:
  - `sqs:ReceiveMessage`
  - `sqs:DeleteMessage`
  - `sqs:GetQueueAttributes`

## External Dependencies
1. **PostgreSQL Database**: Must be accessible from the container
2. **AWS SQS Queue**: Must exist and be accessible with proper IAM permissions
3. **Notification Service**: External HTTP API for sending customer notifications

## Logging
- Logs are written to **stdout** (ECS/CloudWatch compatible)
- Log format: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- Log level: INFO

## Security Best Practices

### Secret Management
**⚠️ IMPORTANT**: Do not hardcode secrets in the Dockerfile or pass them as plain text in production.

#### For ECS Deployment:
Use AWS Secrets Manager or Systems Manager Parameter Store:
```json
{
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
}
```

#### For EKS Deployment:
Use Kubernetes Secrets or AWS Secrets Manager with External Secrets Operator:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: order-processor-secrets
type: Opaque
data:
  DB_PASSWORD: <base64-encoded-password>
  PAYMENT_WEBHOOK_SECRET: <base64-encoded-secret>
```

## Health Check
The application does not expose an HTTP endpoint. Monitor health by:
1. Checking container logs for successful queue polling
2. Monitoring SQS queue metrics (messages received/processed)
3. Checking database for order status updates

## Troubleshooting

### Application fails to start
- Check that all required environment variables are set
- Verify database connectivity: `DB_HOST` must be reachable on port 5432
- Ensure AWS credentials are configured (via IAM role or environment variables)

### Queue polling errors
- Verify `QUEUE_URL` is correct and the queue exists
- Check IAM permissions for SQS access
- Ensure AWS region is correct

### Database connection errors
- Verify `DB_HOST` and `DB_PASSWORD` are correct
- Check network connectivity to the database
- Ensure the `order_worker` user has proper permissions on the `ecommerce` database

### Notification failures
- Verify `NOTIFICATION_SERVICE_URL` is correct and accessible
- Check network connectivity to the notification service
- Review application logs for specific error messages

## Container User
The application runs as a non-root user (`appuser`) for security.

## Dependencies
- `psycopg2-binary==2.9.9` - PostgreSQL adapter
- `boto3==1.34.0` - AWS SDK for Python
- `requests==2.31.0` - HTTP library

## Notes
- This is a long-running background worker that continuously polls the SQS queue
- The application will retry on errors with a 5-second delay
- Order processing includes database updates and external API calls
- Failed orders are logged but not automatically retried (implement dead-letter queue for production)
