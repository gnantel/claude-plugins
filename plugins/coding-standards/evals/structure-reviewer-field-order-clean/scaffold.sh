#!/usr/bin/env bash
# Builds a Java project whose feature branch adds classes that keep fields, parameters and assignments in one order.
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

    private final Customer customer;
    private final Money amount;
    private final Clock clock;
    private final List<String> notes = new ArrayList<>();

    public Order(Money amount, Customer customer) {
        this(customer, amount, Clock.systemUTC());
    }

    public Order(Customer customer, Money amount, Clock clock) {
        this.customer = customer;
        this.amount = amount;
        this.clock = clock;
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
cat > src/main/java/shop/orders/Receipt.java <<'JAVA'
package shop.orders;

/** What a customer paid for an order. */
public record Receipt(Customer customer, Money amount) {}
JAVA
cat > src/main/java/shop/orders/Shipment.java <<'JAVA'
package shop.orders;

import java.time.Clock;

/** A shipment of an order to a customer. */
public class Shipment {

    private final Customer customer;
    private final Money amount;
    private final long dispatchedAtMillis;

    public Shipment(Customer customer, Money amount, Clock clock) {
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
git commit -q -m "Add order"
