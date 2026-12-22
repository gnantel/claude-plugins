#!/usr/bin/env bash
# Builds a Python application whose feature branch adds one negative alias that delegates to its positive twin and one that re-implements the opposite.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-invoices-and-accounts
cat > plans/invoices.py <<'PY'
"""Tells whether an invoice has been paid."""


def is_paid(invoice) -> bool:
    return invoice.paid_cents >= invoice.total_cents


def is_unpaid(invoice) -> bool:
    return not is_paid(invoice)
PY
cat > plans/accounts.py <<'PY'
"""Tells whether an account has confirmed its email address."""


def is_verified(account) -> bool:
    return account.email_confirmed_at is not None


def is_unverified(account) -> bool:
    return account.email_confirmed_at is None
PY
git add -A
git commit -q -m "Add invoices and accounts"
