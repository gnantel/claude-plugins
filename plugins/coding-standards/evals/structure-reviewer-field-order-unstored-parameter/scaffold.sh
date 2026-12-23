#!/usr/bin/env bash
# Builds a Java project whose feature branch adds a class with a constructor parameter that is only used, not stored, before a stored one.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/shop/orders
printf 'package shop.orders;\n\n/** A customer who places orders. */\nrecord Customer(String name) {}\n' > src/main/java/shop/orders/Customer.java
printf 'package shop.orders;\n\n/** An amount of money in cents. */\nrecord Money(long cents) {}\n' > src/main/java/shop/orders/Money.java
git add -A
git commit -q -m "Initial project"

git checkout -q -b add-shipment
cat > src/main/java/shop/orders/Shipment.java <<'JAVA'
package shop.orders;

import java.time.Clock;

/** A shipment of an order to a customer. */
public class Shipment {

    private final Customer customer;
    private final Money amount;
    private final long dispatchedAtMillis;

    public Shipment(Customer customer, Clock clock, Money amount) {
        this.customer = customer;
        this.amount = amount;
        this.dispatchedAtMillis = clock.millis();
    }

    public Customer customer() {
        return customer;
    }

    public Money amount() {
        return amount;
    }

    public long dispatchedAtMillis() {
        return dispatchedAtMillis;
    }
}
JAVA
git add -A
git commit -q -m "Add shipment"
