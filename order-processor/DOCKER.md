# Docker Instructions for order-processor

## Overview
The `order-processor` is a Python-based background worker that processes orders from an AWS SQS queue and updates the PostgreSQL database.

## Image Information
- **Image Name**: `order-processor:latest`
- **Base Image**: Amazon Linux 2023
- **Python Version**: 3.9
- **Application Type**: Background worker (no HTTP server)

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

**Note**: The build context is the repository root, not the `order-processor` directory.

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name order-processor \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e WORKER_QUEUE_URL=your-sqs-queue-url \
  -e NOTIFICATION_SERVICE_URL=your-notification-service-url \
  -e AWS_ACCESS_KEY_ID=your-aws-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-aws-secret-key \
  -e AWS_DEFAULT_REGION=us-east-1 \
  order-processor:latest
```

### Environment Variables

#### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | Database password for `order_worker` user | `your-secure-password` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret | `whsec_live_...` |
| `WORKER_QUEUE_URL` | AWS SQS queue URL for order messages | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | External notification service API endpoint | `https://notifications.internal.example.com/api/send` |
| `AWS_ACCESS_KEY_ID` | AWS credentials for SQS access | - |
| `AWS_SECRET_ACCESS_KEY` | AWS credentials for SQS access | - |
| `AWS_DEFAULT_REGION` | AWS region for SQS | `us-east-1` |

#### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Python logging level | `INFO` |

### Database Configuration

The application connects to PostgreSQL with the following fixed parameters:
- **Port**: 5432
- **Database**: `ecommerce`
- **User**: `order_worker`
- **Password**: Set via `DB_PASSWORD` environment variable

## External Service Dependencies

⚠️ **The application requires the following external services to function:**

1. **PostgreSQL Database**
   - Host: Configured via `DB_HOST`
   - Port: 5432
   - Database: `ecommerce`
   - User: `order_worker`
   - Purpose: Order status updates

2. **AWS SQS**
   - Queue URL: Configured via `WORKER_QUEUE_URL`
   - Purpose: Receives order processing messages
   - Requires: Valid AWS credentials with SQS permissions

3. **External Notification Service**
   - URL: Configured via `NOTIFICATION_SERVICE_URL`
   - Purpose: Sends customer notifications
   - Method: HTTP POST with JSON payload

The application will continuously retry if these services are unavailable.

## Logging

- **Output**: stdout/stderr (visible via `docker logs`)
- **Format**: `%(asctime)s [%(levelname)s] %(name)s: %(message)s`
- **Logger Name**: `order-processor`

### View Logs

```bash
docker logs order-processor
docker logs -f order-processor  # Follow logs in real-time
```

## Health Monitoring

This is a background worker without HTTP endpoints. Monitor health by:
1. Checking container status: `docker ps`
2. Reviewing logs for errors: `docker logs order-processor`
3. Monitoring SQS queue metrics (messages processed)

## Security Recommendations

### Secret Management

⚠️ **Never hardcode secrets in the Dockerfile or pass them as plain text in production.**

For production deployments, use:
- **ECS**: [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS**: [Kubernetes Secrets with AWS Secrets Manager](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or KMS encryption

### IAM Roles (Recommended for AWS)

Instead of using `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, use IAM roles:
- **ECS**: Attach an IAM task role with SQS permissions
- **EKS**: Use IAM roles for service accounts (IRSA)

## Troubleshooting

### Container Exits Immediately
- Check logs: `docker logs order-processor`
- Verify all required environment variables are set
- Ensure AWS credentials are valid

### "Unable to locate credentials" Error
- Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`
- Or use IAM roles (recommended for AWS deployments)

### Database Connection Errors
- Verify `DB_HOST` is accessible from the container
- Check database credentials
- Ensure PostgreSQL port 5432 is accessible
- Verify the `order_worker` user exists with proper permissions

### SQS Connection Errors
- Verify `WORKER_QUEUE_URL` is correct
- Check AWS credentials have SQS permissions (`sqs:ReceiveMessage`, `sqs:DeleteMessage`)
- Ensure the SQS queue exists in the specified region

### Notification Service Errors
- Verify `NOTIFICATION_SERVICE_URL` is accessible
- Check network connectivity to the external service
- Review service API documentation for authentication requirements

## Stopping the Container

```bash
docker stop order-processor
docker rm order-processor
```

## Production Deployment Notes

1. **AWS Credentials**: Use IAM roles instead of access keys
2. **Secrets**: Use AWS Secrets Manager or Parameter Store
3. **Monitoring**: Set up CloudWatch logs and metrics
4. **Scaling**: Deploy multiple instances for high availability
5. **Dead Letter Queue**: Configure SQS DLQ for failed messages
6. **Retry Logic**: The application has built-in retry with 5-second delays
