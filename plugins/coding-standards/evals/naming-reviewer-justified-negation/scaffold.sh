#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a positive predicate negated locally and an unavailable-feature predicate that is the domain's own word.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "plans"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p plans
printf '"""Plans application."""\n' > plans/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-features
cat > plans/features.py <<'PY'
"""Enables the features a plan supports."""

SUPPORTED_FEATURES = {"export", "audit-log"}


def is_supported(feature_name: str) -> bool:
    return feature_name in SUPPORTED_FEATURES


def is_unavailable(feature, plan) -> bool:
    return feature.retired_on is not None or feature.region not in plan.regions


def enable_usable_features(plan, features) -> None:
    for feature in features:
        if is_unavailable(feature, plan):
            continue
        if not is_supported(feature.name):
            continue
        plan.enable(feature.name)
PY
git add -A
git commit -q -m "Add features"
