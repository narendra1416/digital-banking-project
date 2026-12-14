# Digital Banking Platform

**Status**: Approved
**Created**: 2026-12-15
**Mode**: Scaffold

## 1. Project Overview

Build Project 1 only: a production-inspired digital banking portfolio lab for local Minikube. This is not real banking software and must use synthetic data only. Deliver a locally runnable multi-service platform with secure, auditable account transfers and an operations dashboard.

## 2. Services

- **Customer Service**: Python/FastAPI customer profile API; synthetic demo customers only.
- **Account Service**: Python/FastAPI account and balance-read API.
- **Transfer Service**: Python/FastAPI transfer orchestration API with idempotency keys and transactional outbox.
- **Ledger Service**: Python/FastAPI authoritative double-entry ledger; atomic balanced postings, immutable entries, and idempotent transfer posting.
- **Transaction History Service**: Python/FastAPI read model updated asynchronously from ledger events.
- **Notification Service**: Python/FastAPI consumer for transfer events; local development may log synthetic notifications.
- **Web Frontend**: React and TypeScript customer experience and operator dashboard, wired to live APIs.
- **Identity**: Defer Keycloak/JWT integration until after the core MVP; the local demo currently uses synthetic fixtures and must not be exposed as a real banking service.
- **Operations Assistant**: read-only AI operations assistant using sanitized/synthetic metrics and service status only; it must not initiate transfers, change balances, or receive secrets/PII.

## 3. Data Stores

- PostgreSQL with isolated schemas/databases per service; Ledger owns the authoritative double-entry journal.
- RabbitMQ for asynchronous downstream events; Transfer uses an outbox to avoid losing events.
- Keycloak's PostgreSQL store for local identity.
- No production or real customer data; seed only clearly synthetic demo fixtures.

## 4. Architecture

Use Python/FastAPI microservices and a React/TypeScript frontend. Services communicate synchronously over internal HTTP where needed and asynchronously through RabbitMQ events for history and notification projections. Transfers must be idempotent and ledger postings atomic, balanced, and immutable. Include health/readiness endpoints, request correlation, bounded timeouts, and clear local configuration. Containerize services with Docker and deploy locally to Minikube through Kubernetes/Helm, with Ingress routing.

## 5. Security, Quality & Delivery

Provide automated unit/integration tests, API validation, and CI using GitHub Actions. Include linting, coverage, SonarQube integration, SAST, DAST, secret detection, dependency scanning, and container image scanning. Publish container images to GHCR when repository credentials are configured. Manage Kubernetes desired state with Argo CD/GitOps. Do not commit credentials; use local development examples and Kubernetes secrets sourced securely at runtime.

## 6. Design System & UI

**Component Library**: Fluent UI v9

Create a polished responsive digital banking interface with account summaries, recent transactions, transfer workflow, and a read-only operations view. Use synthetic fixtures only. Display transfer states clearly and provide accessible loading, empty, validation, and error states. The operations assistant must be explicitly read-only and use sanitized/synthetic operational data.

## 7. Local Development & Documentation

Document prerequisites, environment setup, local startup, Minikube/Helm deployment, ingress access, test execution, and teardown. Include safe example configuration with no embedded credentials. Scope initial delivery to a working local portfolio lab; cloud provisioning and production compliance claims are out of scope.
