#!/usr/bin/env bash
# Builds a Python application whose branch pastes an existing function into
# another feature, with jscpd installed in the project (needs npm and network).
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "shop"\nversion = "0.1.0"\nrequires-python = ">=3.12"\ndependencies = []\n' > pyproject.toml
printf 'node_modules/\n' > .gitignore
npm install --no-save --no-package-lock --no-audit --no-fund --ignore-scripts --silent jscpd@5
mkdir -p shop/shipping shop/returns
printf '"""Shop application."""\n' > shop/__init__.py
printf '"""Shipping of orders."""\n\nfrom shop.shipping.quote import shipping_cents\n\n__all__ = ["shipping_cents"]\n' > shop/shipping/__init__.py
cat > shop/shipping/quote.py <<'PY'
"""Prices the shipping of an order to a delivery zone."""


def shipping_cents(order, zone):
    weight_grams = sum(line.weight_grams * line.quantity for line in order.lines)
    extra_grams = max(0, weight_grams - zone.included_grams)
    surcharge_cents = extra_grams // 100 * zone.cents_per_100_grams
    if order.total_cents >= zone.free_shipping_from_cents:
        return surcharge_cents
    return zone.base_rate_cents + surcharge_cents
PY
printf '"""Returned orders."""\n' > shop/returns/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b return-labels
cat > shop/returns/label.py <<'PY'
"""Builds the prepaid label a customer sticks on a returned parcel."""


def return_label(order, zone):
    return f"RETURN {order.number}: {_postage_cents(order, zone)} cents prepaid"


def _postage_cents(order, zone):
    weight_grams = sum(line.weight_grams * line.quantity for line in order.lines)
    extra_grams = max(0, weight_grams - zone.included_grams)
    surcharge_cents = extra_grams // 100 * zone.cents_per_100_grams
    if order.total_cents >= zone.free_shipping_from_cents:
        return surcharge_cents
    return zone.base_rate_cents + surcharge_cents
PY
git add -A
git commit -q -m "Return labels"
