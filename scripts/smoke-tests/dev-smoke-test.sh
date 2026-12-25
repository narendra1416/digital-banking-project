#!/usr/bin/env bash

set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8080}"

echo "Starting Digital Banking application smoke tests"
echo "Target: ${BASE_URL}"

check_endpoint() {
    local endpoint="$1"
    local expected_status="${2:-200}"

    echo "Testing: ${endpoint}"

    actual_status=$(curl -sS -o /tmp/smoke-response.txt \
        -w "%{http_code}" \
        --connect-timeout 5 \
        --max-time 15 \
        "${BASE_URL}${endpoint}") || {
            echo "FAILED: Connection error for ${endpoint}"
            return 1
        }

    if [[ "$actual_status" != "$expected_status" ]]; then
        echo "FAILED: ${endpoint}"
        echo "Expected HTTP ${expected_status}, got ${actual_status}"
        cat /tmp/smoke-response.txt
        return 1
    fi

    echo "PASSED: ${endpoint} returned HTTP ${actual_status}"
}

check_endpoint "/"

echo "All application smoke tests passed."
