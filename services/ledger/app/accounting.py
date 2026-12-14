from decimal import Decimal


def build_transfer_entries(
    source_account_id: str,
    destination_account_id: str,
    amount: Decimal,
) -> tuple[tuple[str, Decimal, Decimal], tuple[str, Decimal, Decimal]]:
    """Return balanced debit/credit rows for a positive transfer amount."""
    amount = Decimal(str(amount))
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Amount must be a positive finite value")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Amount must have at most two decimal places")
    if source_account_id == destination_account_id:
        raise ValueError("Source and destination accounts must differ")

    entries = (
        (source_account_id, amount, Decimal("0.00")),
        (destination_account_id, Decimal("0.00"), amount),
    )
    if sum(entry[1] for entry in entries) != sum(entry[2] for entry in entries):
        raise ValueError("Ledger entries must balance")
    return entries
