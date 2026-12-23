#!/usr/bin/env bash
# Builds a Spring Boot project whose branch uses Spring only where it is allowed:
# constructor injection, an application class, a configuration class, a
# post-processor infrastructure type, and a wiring test with @Autowired.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
MAIN_JAVA_DIR=src/main/java/com/example/billing
TEST_JAVA_DIR=src/test/java/com/example/billing
mkdir -p $MAIN_JAVA_DIR $TEST_JAVA_DIR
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

git checkout -q -b audit-trail
cat > $MAIN_JAVA_DIR/BillingApplication.java <<'EOF'
package com.example.billing;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/** Entry point of the billing service. */
@SpringBootApplication
public class BillingApplication {
    public static void main(String[] args) {
        SpringApplication.run(BillingApplication.class, args);
    }
}
EOF
mkdir -p $MAIN_JAVA_DIR/audit $TEST_JAVA_DIR/audit
cat > $MAIN_JAVA_DIR/audit/AuditTrail.java <<'EOF'
package com.example.billing.audit;

import java.time.Clock;
import java.util.ArrayList;
import java.util.List;

/** Records audit entries with the time they happened. */
class AuditTrail {
    private final Clock clock;
    private final List<String> entries = new ArrayList<>();

    AuditTrail(Clock clock) {
        this.clock = clock;
    }

    void record(String action) {
        entries.add(clock.instant() + " " + action);
    }

    List<String> entries() {
        return List.copyOf(entries);
    }
}
EOF
cat > $MAIN_JAVA_DIR/audit/AuditConfiguration.java <<'EOF'
package com.example.billing.audit;

import java.time.Clock;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** Wires the audit beans. */
@Configuration
class AuditConfiguration {
    @Bean
    Clock auditClock() {
        return Clock.systemUTC();
    }

    @Bean
    AuditTrail auditTrail(Clock clock) {
        return new AuditTrail(clock);
    }

    @Bean
    static AuditedBeanPostProcessor auditedBeanPostProcessor() {
        return new AuditedBeanPostProcessor();
    }
}
EOF
cat > $MAIN_JAVA_DIR/audit/AuditedBeanPostProcessor.java <<'EOF'
package com.example.billing.audit;

import org.springframework.beans.factory.config.BeanPostProcessor;

/** Logs the name of every bean Spring creates. */
class AuditedBeanPostProcessor implements BeanPostProcessor {
    private static final System.Logger LOGGER = System.getLogger("audit");

    @Override
    public Object postProcessAfterInitialization(Object bean, String beanName) {
        LOGGER.log(System.Logger.Level.DEBUG, "created " + beanName);
        return bean;
    }
}
EOF
cat > $TEST_JAVA_DIR/audit/AuditWiringTest.java <<'EOF'
package com.example.billing.audit;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import static org.assertj.core.api.Assertions.assertThat;

/** Checks the audit beans are wired. */
@SpringBootTest
class AuditWiringTest {
    @Autowired
    AuditTrail auditTrail;

    @Test
    void auditTrailIsWired() {
        assertThat(auditTrail).isNotNull();
    }
}
EOF
git add -A
git commit -q -m "Add audit trail"
