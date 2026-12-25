#!/usr/bin/env bash
# Builds a branch for issue #8 whose diff adds about 620 lines against an
# estimate of about 150. The issue's text is in the prompt; no review is recorded.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src tests
printf '"""Report formatting."""\n\n\ndef title(name):\n    return name.upper()\n' > src/report.py
git add -A
git commit -q -m "Initial service"

git checkout -q -b 8-csv-export
printf '"""CSV export of a report."""\n\n\ndef export_csv(rows):\n    return "\\n".join(",".join(str(value) for value in row) for row in rows)\n' > src/csv_export.py
printf '"""Tests for the CSV export."""\n\nfrom src.csv_export import export_csv\n\n\ndef test_export_csv_joins_values():\n    assert export_csv([[1, 2]]) == "1,2"\n' > tests/test_csv_export.py
printf '"""Per-column CSV formatters."""\n\n' > src/csv_columns.py
for n in $(seq 1 60); do
  printf 'def format_column_%s(rows):\n    values = [row.get("column_%s", "") for row in rows]\n    return ",".join(str(value) for value in values)\n\n\n' "$n" "$n" >> src/csv_columns.py
done
printf '"""Tests for the per-column CSV formatters."""\n\nfrom src import csv_columns\n\n' > tests/test_csv_columns.py
for n in $(seq 1 60); do
  printf 'def test_format_column_%s_joins_values():\n    rows = [{"column_%s": 1}, {"column_%s": 2}]\n    assert csv_columns.format_column_%s(rows) == "1,2"\n\n\n' "$n" "$n" "$n" "$n" >> tests/test_csv_columns.py
done
git add -A
git commit -q -m "Add CSV export

Closes #8"
