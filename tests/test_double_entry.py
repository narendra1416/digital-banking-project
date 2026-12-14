from decimal import Decimal

import pytest

from services.ledger.app.accounting import build_transfer_entries


def test_transfer_entries_are_balanced_and_target_both_accounts():
    entries = build_transfer_entries("checking", "savings", Decimal("25.00"))

    assert entries == (
        ("checking", Decimal("25.00"), Decimal("0.00")),
        ("savings", Decimal("0.00"), Decimal("25.00")),
    )
    assert sum(entry[1] for entry in entries) == sum(entry[2] for entry in entries)


@pytest.mark.parametrize(
    "amount",
    [Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Infinity"), Decimal("1.001")],
)
def test_invalid_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        build_transfer_entries("checking", "savings", amount)


def test_transfer_to_same_account_is_rejected():
    with pytest.raises(ValueError, match="must differ"):
        build_transfer_entries("checking", "checking", Decimal("25.00"))
