# Docker Instructions for order-processor

## Overview

The **order-processor** is a Python-based background worker that polls an AWS SQS queue for new orders, processes them, updates the PostgreSQL database, and sends notifications via an external HTTP API.

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

## Running the Container

### Basic Run Command

```bash
docker run -d \
  --name order-processor \
  -e DB_HOST=your-database-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.example.com/api/send \
  order-processor:latest
```

### Environment Variables

| Variable | Required | Description | Default Value |
|----------|----------|-------------|---------------|
| `DB_HOST` | ✅ Yes | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | ✅ Yes | PostgreSQL database password | *(see security note below)* |
| `PAYMENT_WEBHOOK_SECRET` | ✅ Yes | Payment webhook verification secret | *(see security note below)* |
| `QUEUE_URL` | ✅ Yes | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | ✅ Yes | External notification service API endpoint | `https://notifications.internal.example.com/api/send` |

### AWS Credentials

The application uses boto3 to access AWS SQS. Provide AWS credentials using one of these methods:

1. **IAM Role (Recommended for ECS/EKS)**:
   - Attach an IAM role with SQS permissions to your ECS task or EKS pod
   - No additional environment variables needed

2. **Environment Variables**:
   ```bash
   -e AWS_ACCESS_KEY_ID=your-access-key \
   -e AWS_SECRET_ACCESS_KEY=your-secret-key \
   -e AWS_DEFAULT_REGION=us-east-1
   ```

3. **AWS Credentials File**:
   ```bash
   -v ~/.aws:/home/appuser/.aws:ro
   ```

## External Dependencies

The application requires the following external services:

### 1. PostgreSQL Database
- **Host**: Configurable via `DB_HOST`
- **Port**: 5432
- **Database**: `ecommerce`
- **User**: `order_processor`
- **Purpose**: Stores order and product data
- **Impact**: Application will log errors if database is unavailable but will continue polling

### 2. AWS SQS Queue
- **Queue URL**: Configurable via `QUEUE_URL`
- **Purpose**: Receives order messages for processing
- **Impact**: Application will log errors if queue is unavailable or credentials are missing

### 3. External Notification Service
- **URL**: Configurable via `NOTIFICATION_SERVICE_URL`
- **Purpose**: Sends order confirmation notifications
- **Impact**: Application will log errors if service is unavailable

## Security Recommendations

⚠️ **IMPORTANT**: This application requires sensitive credentials. Use AWS Secrets Manager or AWS Systems Manager Parameter Store to manage secrets securely.

### For Amazon ECS:
Use [ECS Secrets](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to inject secrets from AWS Secrets Manager:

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

### For Amazon EKS:
Use [Kubernetes Secrets](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or [AWS Secrets and Configuration Provider (ASCP)](https://docs.aws.amazon.com/secretsmanager/latest/userguide/integrating_csi_driver.html):

```yaml
apiVersion: v1
kind: Pod
spec:
  containers:
  - name: order-processor
    env:
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-credentials
          key: password
```

## Logging

The application logs to **stdout** in a structured format compatible with Docker logs and AWS CloudWatch Logs:

```bash
# View logs
docker logs order-processor

# Follow logs
docker logs -f order-processor
```

Log format:
```
2026-04-07 15:54:22,628 [INFO] order-processor: Order processor starting up
2026-04-07 15:54:22,670 [INFO] order-processor: Starting queue poll on https://sqs...
```

## Health Monitoring

This is a background worker without an HTTP endpoint. Monitor health by:

1. **Container Status**: Ensure the container is running
   ```bash
   docker ps | grep order-processor
   ```

2. **Log Monitoring**: Check for continuous polling activity
   ```bash
   docker logs --tail 50 order-processor
   ```

3. **Expected Behavior**:
   - Application starts with "Order processor starting up"
   - Polls SQS queue every 5 seconds
   - Processes orders and logs activity
   - Logs errors for external service failures (expected if services are unavailable)

## Troubleshooting

### Container Exits Immediately
- Check logs: `docker logs order-processor`
- Verify all required environment variables are set

### "Unable to locate credentials" Error
- Ensure AWS credentials are provided (IAM role, environment variables, or credentials file)
- Verify the IAM role/user has `sqs:ReceiveMessage`, `sqs:DeleteMessage` permissions

### Database Connection Errors
- Verify `DB_HOST` is reachable from the container
- Check database credentials are correct
- Ensure PostgreSQL port 5432 is accessible

### Queue Polling Errors
- Verify `QUEUE_URL` is correct
- Check AWS credentials have SQS permissions
- Ensure the SQS queue exists

## Production Deployment

### Amazon ECS (Recommended)
Deploy as an ECS service with:
- **Task Definition**: Use the Docker image from ECR
- **IAM Role**: Attach role with SQS, Secrets Manager permissions
- **Secrets**: Use ECS secrets for sensitive environment variables
- **Logging**: Configure CloudWatch Logs driver
- **Networking**: Ensure security groups allow access to database and external services

### Amazon EKS
Deploy as a Kubernetes Deployment with:
- **Replicas**: 1 (or more for high availability)
- **Secrets**: Use Kubernetes Secrets or ASCP
- **Service Account**: Attach IAM role via IRSA
- **Resource Limits**: Set appropriate CPU/memory limits

## Container User

The application runs as a non-root user (`appuser`) for security best practices.

## Support

For issues or questions about containerization, refer to the AWS Transform documentation.
