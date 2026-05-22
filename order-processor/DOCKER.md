# order-processor — Docker Build & Run Guide

## Overview

`order-processor` is a Python background worker that polls an AWS SQS queue to process
orders, updates a PostgreSQL database, and sends notifications via an internal HTTP service.
It does **not** expose any HTTP port.

---

## Prerequisites

- Docker installed and running
- AWS credentials (IAM role or environment variables) with SQS read/delete permissions
- Access to a PostgreSQL database
- Access to the internal notification service

---

## Building the Image

> ⚠️ **Important:** The build context MUST be the **root of the extracted source directory**
> (the directory containing both `order-processor/` and `web-store/`), NOT the
> `order-processor/` subdirectory itself. The Dockerfile's `COPY` paths are relative to
> the repository root.

```bash
# From the root of the extracted source directory (NOT from inside order-processor/):
docker build -f order-processor/Dockerfile -t order-processor .
```

> ❌ **Do NOT run** `cd order-processor && docker build .` — this will fail because the
> Dockerfile's COPY paths are relative to the repository root, not the Dockerfile's directory.

---

## Running the Container

The worker requires the following environment variables at runtime:

| Variable | Required | Secret | Description |
|---|---|---|---|
| `DB_HOST` | Yes | No | PostgreSQL hostname (default: `prod-db.internal.example.com`) |
| `DB_PASSWORD` | Yes | ✅ Yes | PostgreSQL password |
| `PAYMENT_WEBHOOK_SECRET` | Yes | ✅ Yes | Secret for validating payment webhook signatures |
| `QUEUE_URL` | Yes | No | AWS SQS queue URL (default: `https://sqs.us-east-1.amazonaws.com/123456789/orders`) |
| `NOTIFICATION_SERVICE_URL` | No | No | Internal notification service URL (default: `https://notifications.internal.example.com/api/send`) |
| `AWS_REGION` | No | No | AWS region for SQS (default: `us-east-1`) |

### Example (local testing with explicit credentials)

```bash
docker run --rm \
  -e DB_HOST=localhost \
  -e DB_PASSWORD=your_db_password \
  -e PAYMENT_WEBHOOK_SECRET=your_webhook_secret \
  -e QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/orders \
  -e NOTIFICATION_SERVICE_URL=https://notifications.internal.example.com/api/send \
  -e AWS_ACCESS_KEY_ID=your_access_key \
  -e AWS_SECRET_ACCESS_KEY=your_secret_key \
  -e AWS_DEFAULT_REGION=us-east-1 \
  order-processor
```

### Production (ECS with IAM Task Role — recommended)

In production, do **not** pass AWS credentials as environment variables. Instead, assign an
ECS Task Role with the required SQS and (if needed) Secrets Manager permissions. The worker
will automatically use the task role credentials via the ECS metadata endpoint.

---

## Secret Management

For production deployments, inject secrets using:
- **ECS:** [AWS Secrets Manager integration for ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS:** [Secrets Manager CSI driver](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html) or KMS-encrypted Kubernetes Secrets

**Never** pass `DB_PASSWORD` or `PAYMENT_WEBHOOK_SECRET` as plaintext environment variables
in production.

---

## Required IAM Permissions (ECS Task Role)

```json
{
  "Effect": "Allow",
  "Action": [
    "sqs:ReceiveMessage",
    "sqs:DeleteMessage",
    "sqs:GetQueueAttributes"
  ],
  "Resource": "arn:aws:sqs:us-east-1:123456789012:orders"
}
```

---

## Logging

Logs are written to **stdout** in the format:

```
2026-05-22 20:27:54,859 [INFO] order-processor: Order processor starting up
```

These are compatible with Amazon CloudWatch Logs via the `awslogs` ECS log driver.
