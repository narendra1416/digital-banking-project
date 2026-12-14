from decimal import Decimal

import httpx
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from services.account.app import main as account_service
from services.transfer.app.main import TransferRequest


def test_accounts_report_ledger_unavailable_instead_of_zero_balances(monkeypatch):
    class UnavailableClient:
        def __init__(self, timeout):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def get(self, url):
            raise httpx.ConnectError("ledger is unavailable")

    monkeypatch.setattr(account_service.httpx, "Client", UnavailableClient)

    with pytest.raises(HTTPException) as exc:
        account_service.accounts()

    assert exc.value.status_code == 503


def test_transfer_amount_rejects_fractional_cents():
    with pytest.raises(ValidationError):
        TransferRequest(
            source_account_id="demo-checking",
            destination_account_id="demo-savings",
            amount=Decimal("1.001"),
        )
