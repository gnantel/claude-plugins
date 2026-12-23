# Java Standards

Extends `general.md`. Tooling: Maven, Spotless with Eclipse JDT,
Error Prone, Checkstyle, JUnit 5.

## JV1. Class-level Javadoc as the file header (G6a)

Every top-level type has a class-level Javadoc stating its purpose.

```java
/** Calculates late fees for overdue invoices according to the account's plan. */
public final class LateFeeCalculator {
```

Javadoc on methods and fields follows G6b: only for the public API of a
library. In applications, do not add it.

## JV2. Method length (G3)

Hard max 50 lines per method, including lambdas inside it. Long methods are
usually orchestrators with inlined steps (G2): extract each step into a
private method with a clear name.

## JV3. Predicates (G7)

Extract to small `private boolean isX(...)` / `hasX` / `canX` methods,
including stream `filter` lambdas.

```java
// Bad
if (invoice.getStatus() == Status.OPEN && invoice.getDueDate().isBefore(today) && account.isBillable()) {

// Good
if (isChargeable(invoice, account)) {
```

```java
invoices.stream().filter(this::isChargeable)
```

## JV3a. Negative checks (G17)

For a negative check the JDK lacks, use Apache Commons through a static
import: `CollectionUtils.isNotEmpty` for collections and
`StringUtils.isNotBlank` for strings. Write your own negative predicate only
when no library has one. The Commons checks are null-safe, so they also
replace the null guard.

```java
// Bad
if (items != null && !items.isEmpty()) {

// Good
import static org.apache.commons.collections4.CollectionUtils.isNotEmpty;

if (isNotEmpty(items)) {
```

## JV4. Tests (G8, G9)

- Tests live under `src/test/java`, mirroring the production package.
  No test classes, fixtures or helpers under `src/main`.
- No `@VisibleForTesting`.
- Do not widen visibility for tests: `private` → package-private, `protected`
  or `public` only so a test in the same package can reach it is a violation.
  Test through the public API.
- No test-only constructors, setters or flags. Use constructor injection with
  interfaces, a `Clock` for time and real collaborators or test doubles that
  implement the interface.

## JV5. Narrowest access modifier (G14)

- Fields, methods and nested types are `private` unless something else uses
  them. Package-private when other classes of the same package use them,
  `protected` only for subclasses, and `public` only for what other packages
  use. Never `public` by default.
- Never widen an item so a test can reach it (G9, JV4).

## Spring Boot

Spring Boot conventions live in the separate `spring-boot` plugin, enabled
per project.
