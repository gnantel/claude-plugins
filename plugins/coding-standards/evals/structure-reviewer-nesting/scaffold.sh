#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a function nested three levels
# deep, next to a short two-level loop.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "subscriptions"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p subscriptions
printf '"""Subscriptions application."""\n' > subscriptions/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-renewals-and-holds
cat > subscriptions/renewals.py <<'PY'
"""Queues renewal notices for customers' subscriptions."""


def queue_renewal_notices(accounts, outbox) -> None:
    for account in accounts:
        if account.is_active:
            for subscription in account.subscriptions:
                outbox.add(account.email, subscription.renewal_notice())
PY
cat > subscriptions/holds.py <<'PY'
"""Releases payment holds that have run out."""


def release_expired_holds(holds, today) -> None:
    for hold in holds:
        if hold.expires_on < today:
            hold.release()
PY
git add -A
git commit -q -m "Add renewal notices and hold release"
