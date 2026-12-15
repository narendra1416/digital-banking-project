# Runbook

## Prerequisites

- Docker Desktop or Docker Engine with Compose
- Optional: Minikube, kubectl, Helm
- Optional: GitHub, GHCR credentials

## Compose

```bash
docker compose up --build
```

Stop and remove data:

```bash
docker compose down -v
```

The UI is at `http://localhost:5173`. RabbitMQ management is at `http://localhost:15672` with the local demo credentials `guest/guest`.

## Tests

```bash
python -m pytest tests
docker compose build
cd services/web && npm install && npm run build
```

## Minikube

Build local images into Minikube and install the Ingress controller:

```powershell
minikube start
minikube addons enable ingress
.\scripts\build-minikube-images.ps1
helm upgrade --install banking ./helm/banking --namespace banking --create-namespace
kubectl -n banking get pods
```

The PowerShell script above must be run from PowerShell, not zsh. From zsh, use:

```zsh
minikube start
minikube addons enable ingress
for service in customer account ledger transfer history notification operations web; do
  docker build -t "banking-${service}:dev" -f "services/${service}/Dockerfile" "services/${service}" || exit 1
  minikube image load "banking-${service}:dev" || exit 1
done
helm upgrade --install banking ./helm/banking --namespace banking --create-namespace
kubectl -n banking get pods
```

Add `127.0.0.1 banking.local` to the hosts file, run `minikube tunnel` in an elevated terminal, then open `http://banking.local`. The Helm chart uses local `*:dev` images with `imagePullPolicy: Never`; run the image-build script after changing service code.

## Security and delivery

- No real credentials or PII are committed.
- GitHub Actions workflows are in the repository-root `.github/workflows/` directory.
- Pull requests run tests, SonarQube quality gate, CodeQL, Gitleaks, Trivy filesystem/config and image scans, and ZAP DAST against a temporary Compose stack.
- Pushes to `main` publish scanned, SHA-tagged images to GHCR with SBOM/provenance metadata and keyless Cosign signatures.
- SonarQube requires the `SONAR_HOST_URL` repository variable and `SONAR_TOKEN` secret; the publishing job is blocked if they are missing.
- The image-publish workflow updates `helm/banking/values-ghcr.yaml`; Argo CD syncs that GitOps value file. Ensure GHCR packages are pullable by Minikube.
- Direct Minikube installation uses local `values.yaml` images and does not require Argo CD or GHCR.
