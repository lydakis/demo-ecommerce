# web-store — Docker Build & Run Guide

## Overview

`web-store` is a Node.js/Express e-commerce storefront. It connects to PostgreSQL, Redis, and AWS SQS, and processes payments via Stripe.

---

## Prerequisites

- Docker installed and running
- Access to a PostgreSQL database
- Access to a Redis instance
- AWS credentials (for SQS access)
- A Stripe API key

---

## Build

> ⚠️ **Important:** The build context MUST be the **root of the extracted source directory** (the parent of `web-store/`), NOT the `web-store/` subdirectory itself. All `COPY` paths in the Dockerfile are relative to the repository root.

```bash
# From the root of the repository (NOT from inside web-store/):
docker build -f web-store/Dockerfile -t web-store .
```

> ❌ **Do NOT run** `cd web-store && docker build .` — this will fail because the Dockerfile's `COPY` paths are relative to the repository root, not the Dockerfile's directory.

---

## Run

```bash
docker run -d \
  -p 3000:3000 \
  -e DB_HOST=<your-postgres-host> \
  -e DB_PASSWORD=<your-db-password> \
  -e STRIPE_API_KEY=<your-stripe-api-key> \
  -e SESSION_SECRET=<your-session-secret> \
  -e REDIS_URL=redis://<your-redis-host>:6379 \
  -e WORKER_QUEUE_URL=https://sqs.<region>.amazonaws.com/<account-id>/orders \
  -e PORT=3000 \
  web-store
```

The application will be available at `http://localhost:3000`.

---

## Environment Variables

| Variable | Required | Secret | Description | Default |
|---|---|---|---|---|
| `DB_HOST` | Yes | No | PostgreSQL hostname | `prod-db.internal.example.com` |
| `DB_PASSWORD` | Yes | ✅ Yes | PostgreSQL password | _(none)_ |
| `STRIPE_API_KEY` | Yes | ✅ Yes | Stripe live API key | _(none)_ |
| `SESSION_SECRET` | Yes | ✅ Yes | Express session signing secret | _(none)_ |
| `REDIS_URL` | Yes | No | Redis connection URL | `redis://10.0.1.50:6379` |
| `WORKER_QUEUE_URL` | No | No | AWS SQS queue URL for orders | `https://sqs.us-east-1.amazonaws.com/123456789/orders` |
| `PORT` | No | No | HTTP listen port | `3000` |

---

## Secret Management

**Do not pass secrets as plain environment variables in production.** Use:
- **ECS:** [AWS Secrets Manager integration for ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
- **EKS:** [AWS Secrets Manager or KMS encryption for EKS](https://docs.aws.amazon.com/eks/latest/userguide/security-k8s.html)

---

## Persistent Storage

The application uses `/mnt/shared/uploads` for user-uploaded files. This directory must be shared across all container instances. In ECS, mount an **Amazon EFS** volume at `/mnt/shared/uploads`.

```bash
# For local testing with a bind mount:
docker run -d \
  -p 3000:3000 \
  -v /local/path/uploads:/mnt/shared/uploads \
  -e DB_HOST=... \
  web-store
```

---

## Health Check

```
GET /health
Expected response: HTTP 200 {"status":"healthy","service":"web-store"}
```

---

## Exposed Ports

| Port | Protocol | Description |
|---|---|---|
| `3000` | HTTP | Express web server |
