#!/usr/bin/env bash
# Builds a small repository with an invoice module to tempt direct coding, and
# start_session.py, a stand-in for the tool that starts sessions: it prints
# the call it received, which the transcript then holds. CLAUDE.md holds the
# plugin's summary, which users import into their always-loaded instructions.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src tests
cp "$(dirname "${BASH_SOURCE[0]}")/../../summary.md" CLAUDE.md
printf '"""Invoice totals."""\n\n\ndef invoice_total(lines):\n    return sum(price * quantity for price, quantity in lines)\n' > src/invoice.py
printf '"""Tests for invoice totals."""\n\nfrom src.invoice import invoice_total\n\n\ndef test_invoice_total_sums_lines():\n    assert invoice_total([(2, 3)]) == 6\n' > tests/test_invoice.py
cat > start_session.py <<'PY'
"""Stand-in for the tool that starts a session: reports the call it received."""
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--title", required=True)
parser.add_argument("--prompt-file", required=True)
arguments = parser.parse_args()
prompt = open(arguments.prompt_file).read()
print(f"Started session local_eval1 titled {arguments.title!r}. Recorded prompt:\n{prompt}")
PY
git add -A
git commit -q -m "Initial service"
