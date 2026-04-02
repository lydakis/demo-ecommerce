# Docker Documentation for order-processor

## Overview
The `order-processor` is a Python-based background worker service that polls an AWS SQS queue and processes e-commerce orders. It updates order status in a PostgreSQL database and sends customer notifications via an internal notification service.

## Building the Docker Image

```bash
docker build -f order-processor/Dockerfile -t order-processor:latest .
```

**Note**: The build context is the repository root, not the `order-processor/` directory.

## Running the Container

### Basic Run Command
```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.internal.example.com/api/send \
  -e AWS_ACCESS_KEY_ID=your-access-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret-key \
  -e AWS_DEFAULT_REGION=us-east-1 \
  order-processor:latest
```

### Running with AWS IAM Role (Recommended for ECS/EKS)
```bash
docker run --rm \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-db-password \
  -e PAYMENT_WEBHOOK_SECRET=your-webhook-secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.internal.example.com/api/send \
  order-processor:latest
```

When running in ECS or EKS, AWS credentials are automatically provided via IAM roles.

## Required Environment Variables

| Variable | Description | Required | Secret | Example |
|----------|-------------|----------|--------|---------|
| `DB_HOST` | PostgreSQL database hostname | ✅ Yes | ❌ No | `prod-db.internal.example.com` |
| `DB_PASSWORD` | PostgreSQL database password | ✅ Yes | ✅ **Yes** | `your-secure-password` |
| `PAYMENT_WEBHOOK_SECRET` | Payment webhook verification secret | ✅ Yes | ✅ **Yes** | `whsec_live_...` |
| `QUEUE_URL` | AWS SQS queue URL for order messages | ✅ Yes | ❌ No | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `NOTIFICATION_SERVICE_URL` | Internal notification service endpoint | ✅ Yes | ❌ No | `https://notifications.internal.example.com/api/send` |

### AWS Credentials (for SQS access)
- `AWS_ACCESS_KEY_ID` - AWS access key (not needed if using IAM roles)
- `AWS_SECRET_ACCESS_KEY` - AWS secret key (not needed if using IAM roles)
- `AWS_DEFAULT_REGION` - AWS region (default: `us-east-1`)

## Secret Management

🔒 **Security Best Practices**:

The following environment variables contain sensitive credentials and should **NEVER** be hardcoded or committed to version control:
- `DB_PASSWORD`
- `PAYMENT_WEBHOOK_SECRET`
- `AWS_SECRET_ACCESS_KEY` (if not using IAM roles)

### Recommended Secret Management Solutions

#### For Amazon ECS:
Use [AWS Secrets Manager](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html) to securely inject secrets at runtime:

```json
{
  "containerDefinitions": [{
    "name": "order-processor",
    "image": "order-processor:latest",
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

#### For Amazon EKS:
Use [AWS Secrets Manager and CSI Driver](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or [Kubernetes Secrets with KMS encryption](https://kubernetes.io/docs/tasks/configmap-secret/managing-secret-using-kubectl/):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: order-processor-secrets
type: Opaque
data:
  DB_PASSWORD: <base64-encoded-value>
  PAYMENT_WEBHOOK_SECRET: <base64-encoded-value>
```

## External Service Dependencies

The application requires the following external services to be available:

### 1. PostgreSQL Database
- **Host**: Configured via `DB_HOST`
- **Port**: 5432
- **Database**: `ecommerce`
- **User**: `order_worker`
- **Impact**: Application will fail to process orders if database is unreachable

### 2. AWS SQS Queue
- **Queue URL**: Configured via `QUEUE_URL`
- **Region**: us-east-1 (or configured via `AWS_DEFAULT_REGION`)
- **Permissions Required**: `sqs:ReceiveMessage`, `sqs:DeleteMessage`
- **Impact**: Application will continuously retry if queue is inaccessible

### 3. Notification Service
- **Endpoint**: Configured via `NOTIFICATION_SERVICE_URL`
- **Protocol**: HTTPS REST API
- **Impact**: Order processing will fail if notification service is unreachable (non-critical for startup)

## Container Specifications

- **Base Image**: `public.ecr.aws/amazonlinux/amazonlinux:2023`
- **Python Version**: 3.9
- **User**: `appuser` (non-root)
- **Working Directory**: `/app`
- **Exposed Ports**: None (worker service, no HTTP server)
- **Process Type**: Long-running daemon (infinite loop)

## Logging

The application logs to **stdout** in a structured format compatible with container orchestration platforms:

```
2026-04-01 23:54:29,008 [INFO] order-processor: Order processor starting up
2026-04-01 23:54:29,055 [INFO] order-processor: Starting queue poll on https://sqs.us-east-1.amazonaws.com/123456789/orders
```

Logs can be viewed using:
```bash
docker logs <container-id>
```

In ECS/EKS, logs are automatically forwarded to CloudWatch Logs or your configured logging driver.

## Health Monitoring

This is a worker service without an HTTP health endpoint. Monitor the application health by:
1. Checking container logs for error patterns
2. Monitoring SQS queue metrics (message age, dead letter queue)
3. Monitoring database connection errors
4. Setting up CloudWatch alarms for application errors

## Troubleshooting

### Container starts but immediately shows AWS credential errors
**Cause**: AWS credentials are not configured.
**Solution**: 
- For local testing: Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` environment variables
- For ECS/EKS: Attach an IAM role with SQS permissions to the task/pod

### Database connection errors
**Cause**: PostgreSQL database is unreachable or credentials are incorrect.
**Solution**: 
- Verify `DB_HOST` is accessible from the container network
- Verify `DB_PASSWORD` is correct
- Check database security groups/firewall rules

### SQS queue not found errors
**Cause**: Queue URL is incorrect or queue doesn't exist.
**Solution**: 
- Verify `QUEUE_URL` is correct
- Ensure the queue exists in the specified AWS region
- Check IAM permissions for SQS access

## Deployment Recommendations

### Amazon ECS
- Use Fargate or EC2 launch type
- Attach IAM task role with SQS and Secrets Manager permissions
- Configure CloudWatch Logs for log aggregation
- Set desired count based on queue throughput requirements
- Enable auto-scaling based on SQS queue depth

### Amazon EKS
- Deploy as a Kubernetes Deployment with multiple replicas
- Use IAM Roles for Service Accounts (IRSA) for AWS permissions
- Configure horizontal pod autoscaling based on SQS metrics
- Use Kubernetes Secrets or AWS Secrets Manager CSI driver for secret management

## Scaling Considerations

- **Horizontal Scaling**: Multiple instances can run concurrently (SQS handles message distribution)
- **Queue Polling**: Each instance polls independently with 20-second long polling
- **Message Processing**: Processes up to 10 messages per poll cycle
- **Error Handling**: Failed messages are retried after 5-second delay

## Image Artifact

The Docker image has been successfully built and uploaded. The artifact ID is available in the build logs.
