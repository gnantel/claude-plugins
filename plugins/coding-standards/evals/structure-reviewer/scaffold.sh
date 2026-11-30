#!/usr/bin/env bash
# Builds a Python application whose feature branch adds an over-long function with a
# three-clause condition, and a short helper with a simple two-clause null guard.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[project]\nname = "billing"\nversion = "0.1.0"\n' > pyproject.toml
mkdir -p billing
printf '"""Billing application."""\n' > billing/__init__.py
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-invoice-rendering
{
  printf '"""Renders invoices as plain text for printing."""\n\n\n'
  printf 'def render_invoice(invoice, customer) -> str:\n'
  printf '    lines = []\n'
  for field in number date due_date currency status reference purchase_order terms notes \
               customer_name customer_email customer_phone billing_street billing_city \
               billing_postcode billing_country shipping_street shipping_city shipping_postcode \
               shipping_country subtotal discount tax_rate tax_amount shipping_cost total \
               amount_paid balance payment_method bank_account sort_code iban swift \
               late_fee_rate grace_days account_manager region cost_centre project \
               contract approval_code approver department budget_line \
               created_by created_at updated_by updated_at source channel campaign \
               segment tier; do
    printf '    lines.append(f"%s: {invoice.%s}")\n' "$field" "$field"
  done
  printf '    if invoice.is_overseas and invoice.vat_number and not invoice.vat_exempt:\n'
  printf '        lines.append(f"Reverse charge VAT: {invoice.vat_number}")\n'
  printf '    lines.extend(_customer_note_lines(customer))\n'
  printf '    return "\\n".join(lines)\n\n\n'
  printf 'def _customer_note_lines(customer) -> list[str]:\n'
  printf '    if customer is not None and customer.notes:\n'
  printf '        return [customer.notes]\n'
  printf '    return []\n'
} > billing/invoice_text.py
git add -A
git commit -q -m "Add invoice rendering"
