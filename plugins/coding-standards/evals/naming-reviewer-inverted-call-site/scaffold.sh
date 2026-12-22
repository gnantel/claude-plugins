#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a call site that negates a negative predicate which has a positive twin.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
cat > plans/invoices.py <<'PY'
"""Tells whether an invoice has been paid."""


def is_paid(invoice) -> bool:
    return invoice.paid_cents >= invoice.total_cents


def is_unpaid(invoice) -> bool:
    return not is_paid(invoice)
PY
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-receipts
cat > plans/receipts.py <<'PY'
"""Issues receipts for paid invoices."""

from plans.invoices import is_unpaid


def issue_receipt(invoice, mailer) -> None:
    if not is_unpaid(invoice):
        mailer.send_receipt(invoice)
PY
git add -A
git commit -q -m "Add receipts"
