#!/usr/bin/env bash
# Builds a Spring Boot project whose branch adds a domain class importing a Spring
# helper and a configuration class that injects with @Autowired.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
MAIN_JAVA_DIR=src/main/java/com/example/billing
mkdir -p $MAIN_JAVA_DIR
printf '<project><modelVersion>4.0.0</modelVersion><groupId>com.example</groupId><artifactId>billing</artifactId><version>1</version>\n<parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.3.5</version></parent></project>\n' > pom.xml
cat > $MAIN_JAVA_DIR/BillingApplication.java <<'EOF'
package com.example.billing;

import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Entry point of the billing service. */
@SpringBootApplication
public class BillingApplication {
}
EOF
git add -A
git commit -q -m "Initial service"

git checkout -q -b account-labels
mkdir -p $MAIN_JAVA_DIR/labels
cat > $MAIN_JAVA_DIR/labels/AccountLabeler.java <<'EOF'
package com.example.billing.labels;

import java.time.Clock;

import org.springframework.util.StringUtils;

/** Labels an account with the time the label was made. */
class AccountLabeler {
    private final Clock clock;

    AccountLabeler(Clock clock) {
        this.clock = clock;
    }

    String labelFor(String accountId) {
        if (!StringUtils.hasText(accountId)) {
            return "UNKNOWN";
        }
        return accountId.trim() + "@" + clock.instant();
    }
}
EOF
cat > $MAIN_JAVA_DIR/labels/AccountConfiguration.java <<'EOF'
package com.example.billing.labels;

import java.time.Clock;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** Wires the account beans. */
@Configuration
class AccountConfiguration {
    private Clock clock;

    @Autowired
    void setClock(Clock clock) {
        this.clock = clock;
    }

    @Bean
    AccountLabeler accountLabeler() {
        return new AccountLabeler(clock);
    }
}
EOF
git add -A
git commit -q -m "Add account labels"
