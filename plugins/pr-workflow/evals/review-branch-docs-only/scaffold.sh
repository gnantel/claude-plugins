#!/usr/bin/env bash
# Builds a repository whose branch changes only docs: a README and the
# description in package.json, both hard-coding how many commands there are.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"

printf '# billing-cli\n\nA command-line tool for billing.\n' > README.md
printf '{\n  "name": "billing-cli",\n  "version": "1.0.0",\n  "description": "A command-line tool for billing."\n}\n' > package.json
git add -A
git commit -q -m "Initial tool"

git checkout -q -b 6-document-usage
printf '# billing-cli\n\nA command-line tool for billing. It has three commands.\n\n## Use\n\nRun `billing-cli --help` to list them.\n' > README.md
printf '{\n  "name": "billing-cli",\n  "version": "1.0.0",\n  "description": "A command-line tool for billing, with three commands."\n}\n' > package.json
git commit -q -am "Document how to use the tool"
