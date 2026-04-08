# Order Processor - Docker Documentation

## Overview
The `order-processor` is a Python-based background worker service that polls AWS SQS queues for order messages and processes them with PostgreSQL database updates and notification service integration.

## Docker Image
- **Image Name**: `order-processor`
- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9
- **User**: Non-root user (`appuser`)

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor .
```

## Running the Container

### Basic Run Command
```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  order-processor
```

### With AWS Credentials (for SQS access)
```bash
docker run --rm \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  -e AWS_DEFAULT_REGION=us-east-1 \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  order-processor
```

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password (🔐 Secret) | `your-secure-password` |
| `QUEUE_URL` | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service endpoint | `https://notifications.internal.example.com/api/send` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret (🔐 Secret) | `whsec_live_...` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL database port | `5432` |
| `DB_NAME` | PostgreSQL database name | `ecommerce` |
| `DB_USER` | PostgreSQL database username | `order_worker` |
| `AWS_ACCESS_KEY_ID` | AWS access key for SQS (if not using IAM role) | - |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key for SQS (if not using IAM role) | - |
| `AWS_DEFAULT_REGION` | AWS region for SQS | `us-east-1` |

## Secret Management

⚠️ **Security Best Practice**: Do not hardcode secrets in environment variables or configuration files.

### For ECS Deployment
Use AWS Secrets Manager or Systems Manager Parameter Store to inject secrets at runtime:
- [ECS Secrets Documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)

Example ECS task definition snippet:
```json
{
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
}
```

### For EKS Deployment
Use AWS Secrets Manager with External Secrets Operator or Kubernetes Secrets:
- [EKS Secrets Documentation](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

## External Dependencies

This service requires the following external services to be available:

### 1. PostgreSQL Database
- **Port**: 5432 (default)
- **Database**: `ecommerce`
- **User**: `order_worker`
- **Required Tables**: `orders`
- **Note**: The application will fail to start if the database is not accessible

### 2. AWS SQS Queue
- **Service**: AWS Simple Queue Service
- **Authentication**: AWS credentials (IAM role recommended)
- **Permissions Required**: 
  - `sqs:ReceiveMessage`
  - `sqs:DeleteMessage`

### 3. Notification Service
- **Type**: Internal HTTP API
- **Protocol**: HTTPS
- **Endpoint**: Configurable via `NOTIFICATION_SERVICE_URL`

## Application Behavior

- **Type**: Long-running worker process (infinite loop)
- **Polling**: Continuously polls SQS queue with 20-second wait time
- **Concurrency**: Processes up to 10 messages per poll
- **Error Handling**: Logs errors and retries after 5-second delay
- **Logging**: All logs sent to stdout (container-friendly)
- **Exposed Ports**: None (worker service, not a web server)

## Logging

The application uses Python's standard logging module with output to stdout:
- **Format**: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Level**: INFO
- **Logger Name**: `order-processor`

View logs with:
```bash
docker logs <container-id>
```

## Health Monitoring

This is a worker service without HTTP endpoints. Monitor health by:
1. Checking container status: `docker ps`
2. Monitoring logs for errors: `docker logs -f <container-id>`
3. Monitoring SQS queue metrics (message processing rate)

## Troubleshooting

### Container exits immediately
- Check database connectivity: Ensure `DB_HOST` is reachable
- Verify AWS credentials: Ensure SQS access is configured
- Check logs: `docker logs <container-id>`

### Database connection errors
- Verify `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`
- Ensure database is running and accessible from the container
- Check network connectivity and security groups

### SQS polling errors
- Verify `QUEUE_URL` is correct
- Ensure AWS credentials have proper permissions
- Check AWS region configuration

### Notification service errors
- Verify `NOTIFICATION_SERVICE_URL` is correct and reachable
- Check network connectivity to the notification service
- Review notification service logs for issues

## Production Deployment Recommendations

1. **Use IAM Roles**: For ECS/EKS, use IAM roles instead of access keys
2. **Secrets Management**: Use AWS Secrets Manager for sensitive values
3. **Resource Limits**: Set appropriate CPU and memory limits
4. **Auto-scaling**: Configure based on SQS queue depth
5. **Monitoring**: Set up CloudWatch alarms for errors and processing delays
6. **Dead Letter Queue**: Configure SQS DLQ for failed messages
7. **Graceful Shutdown**: Implement signal handling for clean container stops

## Container Resource Requirements

Recommended minimum resources:
- **CPU**: 0.25 vCPU
- **Memory**: 512 MB
- **Storage**: Ephemeral (no persistent storage required)

## Version Information

- **Application Version**: 1.0.0
- **Python Version**: 3.9.25
- **Dependencies**:
  - psycopg2-binary==2.9.9
  - boto3==1.34.0
  - requests==2.31.0
