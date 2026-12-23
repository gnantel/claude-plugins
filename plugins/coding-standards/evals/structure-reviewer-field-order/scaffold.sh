#!/usr/bin/env bash
# Builds a Java project whose feature branch adds a class with fields and constructor assignments out of parameter order.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/shop/orders
printf 'package shop.orders;\n\n/** A customer who places orders. */\nrecord Customer(String name) {}\n' > src/main/java/shop/orders/Customer.java
printf 'package shop.orders;\n\n/** An amount of money in cents. */\nrecord Money(long cents) {}\n' > src/main/java/shop/orders/Money.java
git add -A
git commit -q -m "Initial project"

git checkout -q -b add-order
cat > src/main/java/shop/orders/Order.java <<'JAVA'
package shop.orders;

import java.time.Clock;
import java.util.ArrayList;
import java.util.List;

/** An order placed by a customer. */
public class Order {

    private static final int MAX_NOTES = 10;

    private final Clock clock;
    private final List<String> notes = new ArrayList<>();
    private final Customer customer;
    private final Money amount;

    public Order(Customer customer, Money amount, Clock clock) {
        this.amount = amount;
        this.clock = clock;
        this.customer = customer;
    }

    public Money amount() {
        return amount;
    }

    public Customer customer() {
        return customer;
    }

    public long placedAtMillis() {
        return clock.millis();
    }

    public int remainingNotes() {
        return MAX_NOTES - notes.size();
    }
}
JAVA
git add -A
git commit -q -m "Add order"
