#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a negative predicate that delegates to its positive twin and calls it.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
cat > plans/features.py <<'PY'
"""Tells which features a plan supports."""

SUPPORTED_FEATURES = {"export", "audit-log"}


def is_supported(feature_name: str) -> bool:
    return feature_name in SUPPORTED_FEATURES
PY
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-unsupported
cat > plans/features.py <<'PY'
"""Tells which features a plan supports."""

SUPPORTED_FEATURES = {"export", "audit-log"}


def is_unsupported(feature_name: str) -> bool:
    return not is_supported(feature_name)


def is_supported(feature_name: str) -> bool:
    return feature_name in SUPPORTED_FEATURES
PY
cat > plans/enable.py <<'PY'
"""Enables the features a plan supports."""

from plans.features import is_unsupported


def enable_feature(plan, feature_name: str) -> None:
    if is_unsupported(feature_name):
        raise ValueError(feature_name)
    plan.enable(feature_name)
PY
git add -A
git commit -q -m "Add unsupported check"
