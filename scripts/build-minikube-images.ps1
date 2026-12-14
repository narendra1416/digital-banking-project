$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$images = @(
    @{ Tag = "banking-customer:dev"; Dockerfile = "services/customer/Dockerfile"; Context = "services/customer" },
    @{ Tag = "banking-account:dev"; Dockerfile = "services/account/Dockerfile"; Context = "services/account" },
    @{ Tag = "banking-ledger:dev"; Dockerfile = "services/ledger/Dockerfile"; Context = "services/ledger" },
    @{ Tag = "banking-transfer:dev"; Dockerfile = "services/transfer/Dockerfile"; Context = "services/transfer" },
    @{ Tag = "banking-history:dev"; Dockerfile = "services/history/Dockerfile"; Context = "services/history" },
    @{ Tag = "banking-notification:dev"; Dockerfile = "services/notification/Dockerfile"; Context = "services/notification" },
    @{ Tag = "banking-operations:dev"; Dockerfile = "services/operations/Dockerfile"; Context = "services/operations" },
    @{ Tag = "banking-web:dev"; Dockerfile = "services/web/Dockerfile"; Context = "services/web" }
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
