# Digital Banking Platform (Portfolio Lab)

> Synthetic, local-only banking lab inspired by production systems. It is not real banking software and has no customer authentication; never expose it to the public internet.

This repository implements Project 1 only. It contains FastAPI services, a React/TypeScript UI, PostgreSQL, RabbitMQ, Docker, Helm/Minikube assets, GitHub Actions workflows, and tests.

## Fastest local start

```bash
docker compose up --build
```

Open `http://localhost:5173`. Services:

- Customer: `http://localhost:8001`
- Account: `http://localhost:8002`
- Ledger: `http://localhost:8003`
- Transfer: `http://localhost:8004`
- History: `http://localhost:8005`
- Notification: `http://localhost:8006`
- Operations assistant: `http://localhost:8007`

All demo data is synthetic and explicitly labeled as demo fixtures.

## Core architecture

- **Ledger** owns an immutable, balanced, double-entry journal.
- **Transfer** stores an idempotency record and retry outbox atomically with request state.
- **Ledger** accepts a transfer posting once: repeated `transfer_id` values return the existing posting.
- **Ledger** records `ledger.posted.v1` events in a database outbox with the journal; a publisher retries until RabbitMQ confirms delivery.
- **History** consumes RabbitMQ events at least once and deduplicates projections by event ID.
- **Frontend** calls live APIs through `/api/*` in Docker and same-origin nginx routes in Kubernetes.
- **Operations** exposes read-only synthetic health information; it is not an LLM-powered assistant.

This MVP does not implement customer login or authorization. All APIs use synthetic demo accounts; do not expose the app publicly or use it for real financial data.

PostgreSQL is the default compose/Kubernetes database. SQLite is not used for the distributed stack.

## Minikube

```powershell
minikube start
minikube addons enable ingress
.\scripts\build-minikube-images.ps1
helm upgrade --install banking ./helm/banking --namespace banking --create-namespace
kubectl -n banking get pods
```

Add `127.0.0.1 banking.local` to the Windows hosts file (or `/etc/hosts`), then run `minikube tunnel` in an elevated terminal and open `http://banking.local`. See `docs/runbook.md`.

## GitHub Actions DevSecOps pipeline

The workflows are stored in this repository's `.github/workflows/` directory, where GitHub Actions discovers them.

On pull requests and pushes to `main`, `banking-ci.yml` gates publishing on:

1. Python unit tests with coverage and frontend production build.
2. SonarQube analysis and quality-gate wait.
3. CodeQL SAST for Python and TypeScript.
4. Gitleaks full-history secret scan.
5. Trivy filesystem, dependency, secret, and Kubernetes configuration scan.
6. Docker build and Trivy CRITICAL/HIGH image scan for every service.
7. OWASP ZAP passive DAST against a temporary Compose deployment.
8. GHCR publishing with SBOM/provenance metadata and keyless Cosign signatures.
9. GitOps image-tag update; Argo CD reads `values-ghcr.yaml` and syncs the new immutable commit tag.

Configure repository variable `SONAR_HOST_URL` and secret `SONAR_TOKEN` before merging: the SonarQube quality gate is required for publishing. Configure GHCR package access so the Minikube cluster can pull the published images. The workflow assumes the deployment branch is `main`.

The DAST workflow can also be started manually. These checks are a portfolio baseline, not a guarantee of production security; review findings and tune policy for your environment.
