#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a negatively named predicate and a negative predicate that re-implements the opposite of its positive twin.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-eligibility-and-seats
cat > plans/eligibility.py <<'PY'
"""Decides which customers may subscribe to a plan."""


def is_not_eligible(customer) -> bool:
    return customer.age < 18 or customer.country not in SUPPORTED_COUNTRIES


def subscribe(customer, plan) -> None:
    if is_not_eligible(customer):
        raise ValueError("customer cannot subscribe")
    plan.add(customer)


SUPPORTED_COUNTRIES = {"CA", "US"}
PY
cat > plans/seats.py <<'PY'
"""Answers whether a plan has seats left."""


def has_seats(plan) -> bool:
    return plan.taken < plan.capacity


def has_no_seats(plan) -> bool:
    return plan.taken >= plan.capacity
PY
git add -A
git commit -q -m "Add eligibility and seats"
