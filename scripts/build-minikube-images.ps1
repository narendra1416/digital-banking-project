$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$images = @(
    @{ Tag = "banking-customer:dev"; Dockerfile = "Dockerfile"; Context = "services/customer" },
    @{ Tag = "banking-account:dev"; Dockerfile = "Dockerfile"; Context = "services/account" },
    @{ Tag = "banking-ledger:dev"; Dockerfile = "Dockerfile"; Context = "services/ledger" },
    @{ Tag = "banking-transfer:dev"; Dockerfile = "Dockerfile"; Context = "services/transfer" },
    @{ Tag = "banking-history:dev"; Dockerfile = "Dockerfile"; Context = "services/history" },
    @{ Tag = "banking-notification:dev"; Dockerfile = "Dockerfile"; Context = "services/notification" },
    @{ Tag = "banking-operations:dev"; Dockerfile = "Dockerfile"; Context = "services/operations" },
    @{ Tag = "banking-web:dev"; Dockerfile = "Dockerfile"; Context = "services/web" }
)

Push-Location $repoRoot
try {
    foreach ($image in $images) {
        Write-Host "Building $($image.Tag) into Minikube..."
        & minikube image build --tag $image.Tag --file $image.Dockerfile $image.Context
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to build $($image.Tag) (exit code $LASTEXITCODE)."
        }
    }
}
finally {
    Pop-Location
}
