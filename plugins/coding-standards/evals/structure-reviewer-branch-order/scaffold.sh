#!/usr/bin/env bash
# Builds a Python application whose feature branch adds a dispatcher with branch helpers
# out of written order and a two-caller helper parked at the bottom of the file.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "auth"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p auth
printf '"""Authentication application."""\n' > auth/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-handlers
cat > auth/handlers.py <<'PY'
"""Handles login and logout requests."""

import time


def dispatch(request) -> str:
    if request.action == "login":
        return _handle_login(request)
    if request.action == "logout":
        return _handle_logout(request)
    return "unknown action"


def _handle_logout(request) -> str:
    _audit_entry("logout", request.user)
    return "bye"


def _handle_login(request) -> str:
    if not _check_password(request):
        return "denied"
    _audit_entry("login", request.user)
    return "welcome"


def _check_password(request) -> bool:
    return request.password == request.stored_password


def _audit_entry(event: str, user: str) -> None:
    print(f"{_timestamp()} {event} {user}")


def _timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")
PY
git add -A
git commit -q -m "Add auth handlers"
