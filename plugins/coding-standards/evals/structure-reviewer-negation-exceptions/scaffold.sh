#!/usr/bin/env bash
# Builds a Python application whose feature branch uses comparison negations, an emptiness test and a predicate negating a library call.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-checks
cat > plans/checks.py <<'PY'
"""Checks the inputs for enabling features on a plan."""

import os

KNOWN_REGIONS = {"ca", "us"}


def is_unreadable(path: str) -> bool:
    return not os.access(path, os.R_OK)


def check_enable_request(plan, region, feature_names, seat_count) -> None:
    if plan.region is not None:
        raise ValueError("plan already has a region")
    if region not in KNOWN_REGIONS:
        raise ValueError(region)
    if plan.seat_count != seat_count:
        raise ValueError(seat_count)
    if not feature_names:
        raise ValueError("no features")
PY
git add -A
git commit -q -m "Add checks"
