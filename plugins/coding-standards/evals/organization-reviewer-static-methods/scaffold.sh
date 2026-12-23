#!/usr/bin/env bash
# Builds a Java application whose branch adds a class with a private helper that uses no instance state.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/billing
printf 'package billing;\n\n/** A monetary amount in cents. */\npublic record Money(long cents) {}\n' > src/main/java/billing/Money.java
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-invoice
cat > src/main/java/billing/Invoice.java <<'JAVA'
package billing;

/** An invoice for one amount. */
class Invoice {
    private final Money amount;

    Invoice(Money amount) {
        this.amount = amount;
    }

    Money total() {
        return new Money(roundedCents(amount.cents()));
    }

    private long roundedCents(long cents) {
        return (cents + 5) / 10 * 10;
    }
}
JAVA
git add -A
git commit -q -m "Add invoice"
