CREATE SCHEMA IF NOT EXISTS ledger;
CREATE SCHEMA IF NOT EXISTS transfer;
CREATE SCHEMA IF NOT EXISTS history;

-- Synthetic demo balances are created by the Ledger service startup.
-- Ledger journals and entries are append-only. This migration intentionally
-- does not include customer PII or production credentials.
