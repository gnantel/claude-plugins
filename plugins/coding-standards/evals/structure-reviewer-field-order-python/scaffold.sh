#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a plain class that assigns attributes out of parameter order.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "billing"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p billing
printf '"""Billing application."""\n' > billing/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-subscription
cat > billing/subscription.py <<'PY'
"""A customer's subscription to a plan."""


class Subscription:
    def __init__(self, plan: str, seats: int, currency: str) -> None:
        self.currency = currency
        self.plan = plan
        self.seats = seats
        self.invoices: list[str] = []

    def seat_count(self) -> int:
        return self.seats
PY
git add -A
git commit -q -m "Add subscription"
