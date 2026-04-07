# Docker Container Guide: order-processor

## Overview
This document provides instructions for building and running the **order-processor** application in a Docker container.

**Application Type**: Background worker (SQS queue processor)  
**Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`  
**Language**: Python 3.9  
**Port**: None (worker process, no HTTP server)

---

## Building the Docker Image

From the repository root directory, run:

```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

---

## Running the Container

### Basic Run Command

```bash
docker run --name order-processor \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.example.com/api/send \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  order-processor:latest
```

### Run with IAM Role (Recommended for ECS/EKS)

When running on AWS ECS or EKS, use IAM roles for service accounts instead of hardcoded credentials:

```bash
docker run --name order-processor \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.example.com/api/send \
  order-processor:latest
```

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL database hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | Database password (⚠️ **SECRET**) | `your-secure-password` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret (⚠️ **SECRET**) | `whsec_live_...` |
| `QUEUE_URL` | AWS SQS queue URL for order processing | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service API endpoint | `https://notifications.example.com/api/send` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `ecommerce` |
| `DB_USER` | Database username | `order_worker` |
| `AWS_REGION` | AWS region for SQS | `us-east-1` |

### AWS Credentials (if not using IAM roles)

| Variable | Description |
|----------|-------------|
| `AWS_ACCESS_KEY_ID` | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key |

---

## Secret Management

⚠️ **IMPORTANT**: Never hardcode secrets in environment variables or commit them to version control.

### Recommended Approaches:

#### For Amazon ECS:
Use [AWS Secrets Manager integration](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html):

```json
{
  "containerDefinitions": [{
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
  }]
}
```

#### For Amazon EKS:
Use [Kubernetes Secrets](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or [AWS Secrets Manager integration](https://docs.aws.amazon.com/eks/latest/userguide/manage-secrets.html).

---

## External Dependencies

### Required Services

1. **PostgreSQL Database**
   - Host: Configured via `DB_HOST`
   - Port: 5432 (default)
   - Database: `ecommerce`
   - User: `order_worker`
   - ⚠️ **Application will fail if database is not accessible**

2. **AWS SQS Queue**
   - Queue URL: Configured via `QUEUE_URL`
   - Region: Configured via `AWS_REGION` or extracted from queue URL
   - ⚠️ **Application will fail if queue is not accessible or credentials are invalid**

3. **Notification Service**
   - API endpoint: Configured via `NOTIFICATION_SERVICE_URL`
   - ⚠️ **Application will log errors but continue processing if notification service is unavailable**

### IAM Permissions Required

The container needs the following IAM permissions for SQS:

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

---

## Application Behavior

### Startup Process
1. Application logs "Order processor starting up"
2. Connects to SQS queue and begins long-polling
3. Processes orders from the queue in batches of up to 10 messages
4. For each order:
   - Updates order status to 'processing' in database
   - Sends notification via notification service
   - Updates order status to 'completed' in database
   - Deletes message from SQS queue

### Error Handling
- Database connection errors: Logged and order processing fails (message remains in queue)
- Notification service errors: Logged and order processing fails (message remains in queue)
- Queue polling errors: Logged and application retries after 5 seconds
- Application runs indefinitely until stopped

### Logging
- **Format**: Standard Python logging with timestamps
- **Output**: stdout/stderr (container-friendly)
- **Log Level**: INFO (includes startup, processing, and error messages)

---

## Health Monitoring

This is a worker application without an HTTP endpoint. Monitor health by:

1. **Container Status**: Ensure container is running
2. **Log Output**: Check for continuous queue polling activity
3. **SQS Metrics**: Monitor queue depth and message processing rate
4. **Database Metrics**: Monitor database connections and query performance

---

## Troubleshooting

### Container starts but immediately exits
- Check that all required environment variables are set
- Verify database connectivity from the container network
- Check AWS credentials and IAM permissions

### "Unable to locate credentials" error
- Ensure AWS credentials are provided via environment variables OR
- Ensure IAM role is attached to ECS task or EKS pod

### "Queue polling error" messages
- Verify `QUEUE_URL` is correct
- Check AWS credentials have SQS permissions
- Verify network connectivity to SQS endpoint

### Database connection errors
- Verify `DB_HOST` is accessible from container network
- Check database credentials are correct
- Ensure database user has appropriate permissions

### Orders not processing
- Check SQS queue has messages
- Verify database is accessible and writable
- Check notification service is responding

---

## Production Deployment Recommendations

1. **Use IAM Roles**: Attach IAM roles to ECS tasks or EKS pods instead of hardcoded credentials
2. **Secret Management**: Store `DB_PASSWORD` and `PAYMENT_WEBHOOK_SECRET` in AWS Secrets Manager
3. **Resource Limits**: Set appropriate CPU and memory limits based on workload
4. **Auto-scaling**: Configure auto-scaling based on SQS queue depth
5. **Monitoring**: Set up CloudWatch alarms for:
   - Container restarts
   - Queue processing lag
   - Database connection errors
   - Notification service failures
6. **Network**: Deploy in private subnets with NAT gateway for outbound connectivity
7. **Database**: Use RDS with connection pooling and read replicas if needed

---

## Container User

The application runs as a non-root user (`appuser`) for security best practices.

---

## Support

For issues or questions about containerization, refer to the AWS Transform documentation or contact your DevOps team.
