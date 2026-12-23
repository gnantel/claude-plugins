#!/usr/bin/env bash
# Builds a Java project whose feature branch negates a collection emptiness check.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/shop/billing
printf 'package shop.billing;\n\n/** An invoice to be mailed. */\nrecord Invoice(String id) {}\n' > src/main/java/shop/billing/Invoice.java
git add -A
git commit -q -m "Initial project"

git checkout -q -b add-invoice-mailer
cat > src/main/java/shop/billing/InvoiceMailer.java <<'JAVA'
package shop.billing;

import java.util.List;

/** Mails the invoices a customer has not yet received. */
public class InvoiceMailer {

    public void mailPending(List<Invoice> pendingInvoices) {
        if (pendingInvoices != null && !pendingInvoices.isEmpty()) {
            pendingInvoices.forEach(this::mail);
        }
    }

    private void mail(Invoice invoice) {
        System.out.println("mailing " + invoice.id());
    }
}
JAVA
git add -A
git commit -q -m "Add invoice mailer"
