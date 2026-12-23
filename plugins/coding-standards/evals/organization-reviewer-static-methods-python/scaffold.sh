#!/usr/bin/env bash
# Builds a Python application whose branch adds a class with a private method that uses neither self nor cls.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "billing"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p billing
printf '"""Billing application."""\n' > billing/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-invoice
cat > billing/invoice.py <<'PY'
"""An invoice for one amount."""


class Invoice:
    def __init__(self, amount_cents: int) -> None:
        self.amount_cents = amount_cents

    def total(self) -> int:
        return self._round_cents(self.amount_cents)

    def _round_cents(self, cents: int) -> int:
        return (cents + 5) // 10 * 10
PY
git add -A
git commit -q -m "Add invoice"
