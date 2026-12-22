#!/usr/bin/env bash
# Builds a Java project whose feature branch adds a class with a nested helper
# separated from its caller by a sibling helper, using static and package-private methods.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/shop/billing
printf 'package shop.billing;\n\nrecord Invoice(String id, java.util.List<Double> amounts) {}\n' > src/main/java/shop/billing/Invoice.java
git add -A
git commit -q -m "Initial project"

git checkout -q -b add-invoice-exporter
cat > src/main/java/shop/billing/InvoiceExporter.java <<'JAVA'
package shop.billing;

/** Renders an invoice as plain text. */
public class InvoiceExporter {

    public String export(Invoice invoice) {
        return buildHeader(invoice) + buildBody(invoice) + buildFooter(invoice);
    }

    static String buildHeader(Invoice invoice) {
        return "Invoice " + invoice.id() + "\n";
    }

    String buildBody(Invoice invoice) {
        StringBuilder body = new StringBuilder();
        for (double amount : invoice.amounts()) {
            body.append(formatLine(amount));
        }
        return body.toString();
    }

    private String buildFooter(Invoice invoice) {
        double total = invoice.amounts().stream().mapToDouble(Double::doubleValue).sum();
        return "Total: " + roundedAmount(total) + "\n";
    }

    String formatLine(double amount) {
        return "- " + roundedAmount(amount) + "\n";
    }

    static double roundedAmount(double amount) {
        return Math.round(amount * 100.0) / 100.0;
    }
}
JAVA
git add -A
git commit -q -m "Add invoice exporter"
