# Digital Banking Platform

A portfolio-grade, synthetic digital banking lab built with microservices, React, PostgreSQL, RabbitMQ, Docker, Kubernetes, Helm, GitHub Actions, and Argo CD.

> [!WARNING]
> This project contains synthetic demo data only. It does not provide customer authentication or production authorization controls. Never use real customer data or expose this application to the public internet.

## Table of contents

- [What you can run](#what-you-can-run)
- [Architecture](#architecture)
- [Synthetic transfer flow](#synthetic-transfer-flow)
- [Prerequisites](#prerequisites)
- [Run locally with Docker Compose](#run-locally-with-docker-compose)
- [Run on Minikube](#run-on-minikube)
- [Run tests](#run-tests)
- [DevSecOps pipeline](#devsecops-pipeline)
- [Service endpoints](#service-endpoints)
- [Repository structure](#repository-structure)
- [Troubleshooting](#troubleshooting)
- [Safety and limitations](#safety-and-limitations)

## What you can run

- A React and TypeScript banking dashboard
- Synthetic customer and account data
- Synthetic account-to-account transfers
- Double-entry ledger postings
- Idempotent transfers and journal postings
- RabbitMQ event publishing and history projection
- Read-only operations health checks
- Docker Compose and Kubernetes deployment options
- Automated tests and DevSecOps security checks

## Architecture

```mermaid
flowchart LR
    User["Browser"] --> Web["React Web UI"]
    Web -->|"GET /api/accounts<br/>GET /api/transactions"| Account["Account API"]
    Web -->|"POST /api/transfers"| Transfer["Transfer API"]

    Customer["Customer API"]
    Account --> Ledger["Ledger API"]
    Transfer --> Ledger
    Transfer --> DB["PostgreSQL"]
    Ledger --> DB
    History["History API"] --> DB

    Ledger -->|"ledger.posted.v1"| Outbox["Ledger Database Outbox"]
    Outbox --> Publisher["RabbitMQ Publisher"]
    Publisher --> Rabbit["RabbitMQ"]
    Rabbit --> History
    Rabbit --> Notification["Notification Consumer"]

    subgraph Kubernetes["Docker Compose or Kubernetes"]
        Web
        Customer
        Account
        Ledger
        Transfer
        History
        Notification
        Operations["Operations API"]
    end
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| Web | React/TypeScript dashboard and nginx reverse proxy |
| Customer | Synthetic customer information |
| Account | Account data and account lookup |
| Ledger | Immutable, balanced double-entry journal |
| Transfer | Idempotency, transfer state, and retry outbox |
| History | RabbitMQ event consumption and deduplicated transaction projection |
| Notification | Demonstrates RabbitMQ consumer processing |
| Operations | Read-only synthetic service health summary |
| PostgreSQL | Transfer, ledger, journal, outbox, and projection data |
| RabbitMQ | Decoupled delivery of ledger posted events |

## Synthetic transfer flow

```mermaid
sequenceDiagram
    actor User
    participant Web
    participant Transfer
    participant PostgreSQL
    participant Ledger
    participant RabbitMQ
    participant History

    User->>Web: Enter source, destination, and amount
    Web->>Transfer: POST /api/transfers<br/>Idempotency-Key
    Transfer->>PostgreSQL: Store request and outbox atomically
    Transfer->>Ledger: POST journal posting
    Ledger->>PostgreSQL: Write debit and credit entries
    Ledger->>PostgreSQL: Store ledger.posted.v1 in outbox
    Ledger-->>Transfer: Posting confirmed
    Ledger->>RabbitMQ: Publish ledger.posted.v1
    RabbitMQ-->>Ledger: Broker acknowledgement
    RabbitMQ->>History: Deliver event
    History->>PostgreSQL: Deduplicate event ID and project transaction
    Transfer-->>Web: Accepted, posted, or failed status
    Web-->>User: Synthetic transfer confirmation
```

### Reliability controls

- The Transfer service stores the idempotency record and retry outbox in the same database transaction.
- Repeated `Idempotency-Key` values do not create duplicate transfer requests.
- The Ledger service uses `transfer_id` as an idempotency key for journal postings.
- Ledger events are written to a database outbox before delivery.
- The history projection deduplicates events by event ID and is safe to receive more than once.
- PostgreSQL, rather than SQLite, is used for the distributed Docker and Kubernetes stack.

## Prerequisites

### Docker Compose

- Docker Desktop or Docker Engine
- Docker Compose v2
- Python 3.12 for local tests
- Node.js 22 and npm for frontend development

### Minikube

Install the following only when using Kubernetes:

- Docker Desktop or Docker Engine
- Minikube
- kubectl
- Helm 3
- Windows PowerShell for the supplied image-build script

## Run locally with Docker Compose

### 1. Start all services

From the repository root:

```bash
docker compose up --build
```

The first run builds the images and initializes PostgreSQL.

### 2. Open the applications

| Application | Address |
|---|---|
| Banking dashboard | http://localhost:5173 |
| Customer API | http://localhost:8001 |
| Account API | http://localhost:8002 |
| Ledger API | http://localhost:8003 |
| Transfer API | http://localhost:8004 |
| History API | http://localhost:8005 |
| Notification API | http://localhost:8006 |
| Operations API | http://localhost:8007 |
| RabbitMQ management | http://localhost:15672 |

RabbitMQ local demo credentials:

```text
Username: guest
Password: guest
```

### 3. Exercise a synthetic transfer

1. Open http://localhost:5173.
2. Select a source account.
3. Select a destination account.
4. Enter a positive amount.
5. Select **Review synthetic transfer**.
6. Refresh or check recent activity to verify the posting.

You can also call the transfer API directly:

```bash
curl -X POST "http://localhost:8004/transfers" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: demo-transfer-001" \
  -H "X-Correlation-ID: readme-demo" \
  -d "{\"source_account_id\":\"demo-checking\",\"destination_account_id\":\"demo-savings\",\"amount\":25.00,\"description\":\"Synthetic README transfer\"}"
```

PowerShell users can use `Invoke-RestMethod` instead of the Windows `curl.exe` command:

```powershell
$body = @{
    source_account_id = "demo-checking"
    destination_account_id = "demo-savings"
    amount = 25.00
    description = "Synthetic README transfer"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://localhost:8004/transfers" `
  -ContentType "application/json" `
  -Headers @{
      "Idempotency-Key" = "demo-transfer-001"
      "X-Correlation-ID" = "readme-demo"
  } `
  -Body $body
```

### 4. Stop or reset

Stop containers while preserving data:

```bash
docker compose down
```

Stop containers and delete the PostgreSQL volume:

```bash
docker compose down -v
```

## Run on Minikube

### 1. Start Minikube and Ingress

```powershell
minikube start
minikube addons enable ingress
```

### 2. Build local service images

```powershell
.\scripts\build-minikube-images.ps1
```

The script builds all service images into the Minikube Docker environment.

### 3. Install the Helm chart

```powershell
helm upgrade --install banking ./helm/banking `
  --namespace banking `
  --create-namespace
```

### 4. Verify the deployment

```powershell
kubectl -n banking get pods
kubectl -n banking get services
kubectl -n banking get ingress
```

Wait until the pods report `Running` and are ready.

### 5. Configure local DNS

Add this entry to `C:\Windows\System32\drivers\etc\hosts`:

```text
127.0.0.1 banking.local
```

Administrative access is required to edit the file.

### 6. Start the tunnel and open the application

Run this in an elevated PowerShell terminal:

```powershell
minikube tunnel
```

Open http://banking.local.

### 7. Upgrade after code changes

```powershell
.\scripts\build-minikube-images.ps1
helm upgrade banking ./helm/banking --namespace banking
kubectl -n banking rollout restart deployment
```

### 8. Remove the release

```powershell
helm uninstall banking --namespace banking
kubectl delete namespace banking
minikube stop
```

## Run tests

### Python tests

From the repository root:

```bash
python -m pip install pytest pytest-cov
python -m pip install -r services/transfer/requirements.txt
python -m pip install -r services/ledger/requirements.txt
python -m pytest --cov=services --cov-report=term-missing tests
```

### Frontend build

```powershell
cd services\web
npm ci
npm run build
cd ..\..
```

### Docker image build check

```bash
docker compose build
```

## DevSecOps pipeline

```mermaid
flowchart LR
    Commit["Pull Request or Push"] --> Tests["Unit Tests and Frontend Build"]
    Tests --> Sonar["SonarQube Quality Gate"]
    Tests --> CodeQL["CodeQL SAST"]
    Tests --> DAST["Temporary Compose ZAP DAST"]
    Commit --> Gitleaks["Gitleaks Secret Scan"]
    Commit --> TrivyFS["Trivy Filesystem and Config Scan"]
    Tests --> ImageScan["Build and Trivy Scan Images"]

    Sonar --> Gate{"All gates pass?"}
    CodeQL --> Gate
    DAST --> Gate
    Gitleaks --> Gate
    TrivyFS --> Gate
    ImageScan --> Gate

    Gate -->|"Main branch only"| GHCR["Publish Immutable SHA Images"]
    GHCR --> Sign["Cosign Signature and Provenance"]
    Sign --> GitOps["Update values-ghcr.yaml"]
    GitOps --> Argo["Argo CD Sync"]
    Argo --> Cluster["Kubernetes Deployment"]
```

The workflow in `.github/workflows/banking-ci.yml` runs on pull requests and pushes to `main`.

Pipeline stages include:

1. Python unit tests with coverage
2. React/TypeScript production build
3. SonarQube analysis and quality-gate wait
4. CodeQL analysis for Python and TypeScript
5. Gitleaks full-history secret scan
6. Trivy filesystem, dependency, secret, and Kubernetes configuration scan
7. Docker image build and Trivy CRITICAL/HIGH scan
8. OWASP ZAP DAST against a temporary Compose deployment
9. GHCR publishing with SBOM and provenance metadata
10. Keyless Cosign signing
11. GitOps image-tag update and Argo CD deployment

### Required GitHub configuration

For SonarQube:

| Type | Name | Purpose |
|---|---|---|
| Repository variable | `SONAR_HOST_URL` | SonarQube server URL |
| Repository secret | `SONAR_TOKEN` | SonarQube authentication token |

Publishing also requires GitHub Packages permissions for `GITHUB_TOKEN`.

The workflow publishes only from `main`. It updates `helm/banking/values-ghcr.yaml` with the immutable commit SHA, and the Argo CD Application in `gitops/application.yaml` deploys that Helm values file.

## Service endpoints

The exact routes are implemented by each FastAPI service. Standard local health patterns include:

| Service | Base URL |
|---|---|
| Customer | http://localhost:8001 |
| Account | http://localhost:8002 |
| Ledger | http://localhost:8003 |
| Transfer | http://localhost:8004 |
| History | http://localhost:8005 |
| Notification | http://localhost:8006 |
| Operations | http://localhost:8007 |

The UI proxies internal requests under `/api/*` for Docker Compose and Kubernetes deployments.

## Repository structure

```text
.
├── .github/workflows/       GitHub Actions CI, security, and DAST workflows
├── docs/                    Operational documentation
├── gitops/                  Argo CD Application manifest
├── helm/banking/            Kubernetes Helm chart
├── migrations/              PostgreSQL schema migrations
├── scripts/                 Windows Minikube image-build helper
├── services/
│   ├── account/             Account API
│   ├── customer/            Customer API
│   ├── history/             RabbitMQ history projection
│   ├── ledger/              Double-entry ledger
│   ├── notification/        RabbitMQ notification consumer
│   ├── operations/          Synthetic operations assistant
│   ├── transfer/            Transfer orchestration
│   └── web/                 React UI and nginx reverse proxy
├── tests/                   Python test suite
├── docker-compose.yml       Local distributed deployment
└── README.md
```

## Troubleshooting

### Containers fail to start

```bash
docker compose down
docker compose up --build
docker compose ps
docker compose logs
```

### Dashboard reports that APIs are unavailable

Check the service containers and ports:

```bash
docker compose ps
docker compose logs web
docker compose logs account
docker compose logs ledger
docker compose logs transfer
```

### RabbitMQ events are not projected

Verify that RabbitMQ is healthy and inspect the consumers:

```bash
docker compose ps rabbitmq history notification
docker compose logs rabbitmq
docker compose logs history
docker compose logs ledger
```

Open http://localhost:15672 and confirm that queues, consumers, and deliveries exist.

### Reset database data

```bash
docker compose down -v
docker compose up --build
```

### Minikube pods are not ready

```powershell
kubectl -n banking get pods
kubectl -n banking describe pod <pod-name>
kubectl -n banking logs <pod-name>
```

Check that local images are available after rebuilding:

```powershell
minikube image ls
```

### `banking.local` cannot be reached

Verify all three steps:

1. The host entry points to `127.0.0.1`.
2. The Minikube NGINX Ingress add-on is enabled.
3. An elevated terminal is running `minikube tunnel`.

## Safety and limitations

- Synthetic demo accounts and values only
- No real authentication or authorization
- No production encryption, key management, or secrets store
- No real payment, clearing, or settlement integration
- No production-grade observability or disaster recovery
- DevSecOps checks are a portfolio baseline, not a security certification
- The operations assistant is read-only; it is not an LLM-powered service

Additional operational guidance is available in [docs/runbook.md](./docs/runbook.md).
