#!/usr/bin/env bash
# Builds a Java application whose branch adds instance methods that use no state but are exempt from the static method rule.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
mkdir -p src/main/java/shipping
printf 'package shipping;\n\n/** Something that has a label. */\npublic interface Labelled {\n    String label();\n}\n' > src/main/java/shipping/Labelled.java
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-shipping
cd src/main/java/shipping
cat > Shipment.java <<'JAVA'
package shipping;

/** A shipment whose surcharge depends on the kind of shipment. */
abstract class Shipment {
    private final long weightGrams;

    Shipment(long weightGrams) {
        this.weightGrams = weightGrams;
    }

    long costCents() {
        return weightGrams * 2 + surchargeCents();
    }

    String describe() {
        return "shipment of " + weightGrams + " g";
    }

    protected long surchargeCents() {
        return 0;
    }
}
JAVA
cat > ExpressShipment.java <<'JAVA'
package shipping;

/** A shipment delivered the next day. */
class ExpressShipment extends Shipment {
    ExpressShipment(long weightGrams) {
        super(weightGrams);
    }

    @Override
    String describe() {
        return "express shipment";
    }
}
JAVA
cat > StandardShipment.java <<'JAVA'
package shipping;

/** A shipment delivered within a week. */
class StandardShipment extends Shipment implements Labelled {
    StandardShipment(long weightGrams) {
        super(weightGrams);
    }

    @Override
    public String label() {
        return "STANDARD";
    }
}
JAVA
cat > PriceFormatter.java <<'JAVA'
package shipping;

import org.springframework.stereotype.Service;

/** Formats prices for customers; injected where prices are shown. */
@Service
public class PriceFormatter {
    public String formatCents(long cents) {
        return String.format("%d.%02d", cents / 100, cents % 100);
    }
}
JAVA
cat > ShippingConfig.java <<'JAVA'
package shipping;

import java.time.Clock;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** Wiring for the shipping feature. */
@Configuration
class ShippingConfig {
    @Bean
    Clock clock() {
        return Clock.systemUTC();
    }
}
JAVA
cat > QuoteController.java <<'JAVA'
package shipping;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/** Answers shipping quote requests. */
@RestController
class QuoteController {
    private final PriceFormatter formatter;

    QuoteController(PriceFormatter formatter) {
        this.formatter = formatter;
    }

    @GetMapping("/quote")
    String quote() {
        return formatter.formatCents(new ExpressShipment(500).costCents());
    }
}
JAVA
mkdir -p ../checkout
cat > ../checkout/Checkout.java <<'JAVA'
package checkout;

import shipping.Labelled;
import shipping.PriceFormatter;

/** Prints the shipping line of a receipt. */
public class Checkout {
    private final PriceFormatter formatter;

    public Checkout(PriceFormatter formatter) {
        this.formatter = formatter;
    }

    public String shippingLine(Labelled shipment, long cents) {
        return shipment.label() + " " + formatter.formatCents(cents);
    }
}
JAVA
cd ../../../..
git add -A
git commit -q -m "Add shipping"
