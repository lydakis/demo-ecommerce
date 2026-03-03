# Order Processor Docker Container

## Overview
The Order Processor is a Python-based background worker service that processes orders from an AWS SQS queue, updates database records, and sends notifications to customers.

## Building the Image

```bash
docker build -f order-processor/Dockerfile -t order-processor .
```

## Running the Container

### Required Environment Variables
The following environment variables MUST be set:

- `DB_HOST` - PostgreSQL database hostname
- `DB_PASSWORD` - PostgreSQL database password (sensitive)
- `PAYMENT_WEBHOOK_SECRET` - Secret key for payment webhook validation (sensitive)
- `QUEUE_URL` - AWS SQS queue URL for processing orders
- `NOTIFICATION_SERVICE_URL` - Internal notification service API endpoint

### Optional Environment Variables
- `DB_NAME` - Database name (default: ecommerce)
- `DB_USER` - Database username (default: order_worker)
- `DB_PORT` - Database port (default: 5432)
- `AWS_REGION` - AWS region for SQS client (default: us-east-1)

### AWS Credentials
The container requires AWS credentials for SQS access. Provide these via:
- IAM role (recommended for ECS/EKS)
- Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
- AWS credentials file

### Example Docker Run Command

```bash
docker run -d \
  --name order-processor \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://your-notification-service/api/send \
  -e AWS_ACCESS_KEY_ID=your-aws-key \
  -e AWS_SECRET_ACCESS_KEY=your-aws-secret \
  order-processor
```

## External Dependencies
The application requires the following external services to be available:

1. **PostgreSQL Database** (port 5432)
   - Must contain an 'orders' table
   - User must have UPDATE permissions

2. **AWS SQS Queue**
   - Must be accessible with provided AWS credentials
   - Queue messages should contain JSON with 'order_id' and 'email' fields

3. **Notification Service**
   - HTTP API endpoint accepting POST requests
   - Should accept JSON payload with 'type', 'order_id', and 'email' fields

## Secret Management
For production deployments, consider using:
- **ECS**: [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS**: [Kubernetes secrets with AWS integration](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

## Health Monitoring
The application logs to stdout and will exit if critical errors occur:
- Database connection failures
- SQS access issues  
- Invalid message formats

Monitor logs for error patterns and ensure external dependencies are available.

## Container Specifications
- **Base Image**: Amazon Linux 2023
- **Runtime User**: appuser (non-root)
- **Working Directory**: /app
- **Python Version**: 3.x
- **Key Dependencies**: psycopg2-binary, boto3, requests