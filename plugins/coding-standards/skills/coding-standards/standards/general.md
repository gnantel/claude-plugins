# General Coding Standards

These rules apply to every language. Language files (`python.md`, `rust.md`,
`typescript.md`, `java.md`) add specifics and override thresholds where stated.

Formatting and lint are delegated to each project's standard tooling. These
rules cover what tooling cannot judge. Each rule has an ID so reviews can cite it.

## Thresholds

| | Java | Python | TypeScript | Rust |
|---|---|---|---|---|
| Function/method hard max | 50 lines | 50 lines | 50 lines | 100 lines |
| File: refactoring target | 300 lines | 300 lines | 300 lines | 300 lines |

The hard max is a ceiling, not a target. Most functions should be far shorter.
Rust gets more room only because large `match` expressions are idiomatic; a long
Rust function that is *not* mostly a `match` is held to the same spirit as 50.

---

## G1. Many short functions with clear names

Prefer many very short functions over a few long ones. A function's name should
say exactly what it does, so the reader rarely needs to look inside.

**Why:** Short, well-named functions make code read like a description of
intent, and they make each piece easy to understand, change and test.

**Watch out for:** over-extraction. A wrapper that only renames a single obvious
call, or a name vaguer than the code it hides (`handle`, `process`, `doStuff`),
makes things worse. Extraction is only good when the name adds clarity.

## G2. Orchestrators read like a script

When a function must do several things, it becomes an orchestrator: it decides
and delegates, and each step lives in its own function. The orchestrator should
read cleanly top to bottom: "if this, call that; else if this, call that".

Bad:
```
function importOrders(file):
    rows = []
    for line in readLines(file):
        if line.trim() == "" or line.startsWith("#"):
            continue
        parts = line.split(",")
        rows.append(Order(parts[0], parseMoney(parts[1]), parseDate(parts[2])))
    for order in rows:
        if order.total > 0 and order.date <= today():
            db.insert(order)
        else:
            log.warn("skipping", order)
```

Good:
```
function importOrders(file):
    orders = parseOrders(file)
    for order in orders:
        if isImportable(order):
            save(order)
        else:
            reportSkipped(order)
```

An orchestrator should contain almost no low-level detail (string handling,
index math, raw I/O). If it does, that detail belongs in a step function.

## G3. Function length

Functions over the language's hard max (see Thresholds) must be broken up.
Anything approaching it should be questioned: it is usually an orchestrator
with its steps inlined (see G2).

## G4. File length signals too many concepts

A file over 300 lines is a refactoring target. A long file is usually doing
more than one thing. Find the separate concepts inside it and give each its
own file/module/class. Do not split arbitrarily (`utils2`, `part_b`) just to
hit the number; split along concepts.

## G5. Clear variable names

Names say what a value *is* in domain terms: `unpaidInvoices`, not `list2`,
`data`, `tmp` or `res`. Single-letter names are fine only for tiny scopes with
a conventional meaning (loop index `i`, coordinates `x`/`y`, a lambda's sole
parameter). Avoid abbreviations unless they are universal in the domain.

## G6. Comments almost never

If you feel a comment is needed, first make the code clearer: rename, extract
a well-named function, introduce an explaining variable. Comments are for
truly exceptional cases, typically a *why* that code cannot express: a
workaround for an external bug, a non-obvious constraint, a surprising
performance decision.

Never acceptable:
- Comments restating what the code does (`// increment counter`).
- Section-divider comments inside a function (`// --- validate ---`): those
  sections should be functions.
- Commented-out code.
- Comments explaining an unclear name instead of fixing the name.

Bad:
```
// check if user can access the report
if user.role == ADMIN or (user.team == report.team and user.is_active):
```

Good:
```
if canAccess(user, report):
```

### G6a. File header comment (required)

Every source file starts with a comment stating its purpose: what this
file/module/class is for, usually in one to three sentences. The language files
say where it goes. It describes the concept, not the implementation, and should
stay true as the code evolves.

When a reader needs to know why the domain or an outside constraint makes the
module behave as it does in order to change it safely, and the code can't say
so, that rationale belongs in the header too. Keep it concise, but give it the
paragraphs it needs: don't cut it down to a summary that no longer explains
anything.

A walkthrough of the implementation (its steps, functions and data structures)
is not rationale: rationale stays true if the code is rewritten.

### G6b. API documentation for libraries only

Doc comments on public API items (Javadoc, Python docstrings, Rust `///`,
TSDoc) are acceptable **only in libraries** meant to be consumed by others.
In applications, names and types are the documentation.

## G7. Extract long or compound predicates

Conditions that take effort to read are extracted into tiny, well-named
predicate functions (`isExpired`, `hasOverdueInvoices`, `canRetry`).

This is a judgment call, not a mechanical rule:
- **Extract** when the reader has to stop and decode the condition, when it
  mixes several concepts, or when it has three or more clauses.
- **Fine to leave inline:** a simple two-clause guard where both parts are
  obvious, such as a null/None check plus one property test
  (`x is not None and x.isActive`).
- If the same condition appears twice, always extract it.

Applies to `if`, `while`, ternaries, match guards and filter lambdas alike.

## G8. Tests are separate from implementation

Test code lives in separate files from production code. Production files
contain no test functions, test modules, fixtures or test helpers. See the
language file for where tests go; Rust and TypeScript keep them in a `tests/`
folder inside the feature (TypeScript unless the project does otherwise).

## G9. Never modify implementation just for testability

There is always a way to test without adding test-specific code to the
implementation.

Not acceptable:
- Widening visibility (public, protected, package-private, `pub`, `pub(crate)`,
  exporting) only so a test can reach something.
- Test-only annotations or markers in production code (`@VisibleForTesting`,
  `#[cfg(test)]` outside the test module declaration, `if TESTING`).
- Test-only constructors, setters, flags, hooks or branches.

Acceptable, because it is good design rather than a test hack:
- Depending on an interface/trait/protocol instead of a concrete type.
- Injecting collaborators, a clock, a random source or configuration.
- Splitting a class or module so each part can be tested through its public
  surface.

If something is hard to test, that is a design signal: restructure so the
behavior is reachable through a real public surface, then test that.

## G10. Organize code by feature, not by layer

Group code by the feature or domain concept it serves, not by its technical
role. Everything one feature needs (entry points, logic, persistence,
configuration, settings and their tests) lives together in that feature's
directory, package or module.

Bad:
```
src/
  controllers/   invoice_controller, customer_controller
  services/      invoice_service, customer_service
  repositories/  invoice_repository, customer_repository
  models/        invoice, customer
  utils/
```

Good:
```
src/
  invoices/      routes, invoice, late_fees, invoice_store, tests
  customers/     routes, customer, customer_store, tests
  money/         (shared concept used by several features)
```

- **Top-level directories are features**, never layers. Directory or package
  names like `controllers`, `services`, `repositories`, `models`, `dto`,
  `handlers`, `middleware`, `routes`, `utils`, `helpers` or `common` at the
  top level are violations.
- **Inside a feature, split by sub-concept.** A large feature may have
  sub-modules, including a role-named one when it is a coherent part of that
  feature (for example `viewer/renderer/`).
- **Code used by one feature lives in that feature.** Only code shared by
  several features moves out, into a module named for the concept it
  represents (`money`, `clock`, `http_client`), never into a `utils` or
  `common` grab bag.
- **Features expose a small surface.** Judge exposure at the feature's
  boundary, not per file: files inside a feature may expose things to each
  other as the language requires. Other features use only the feature's
  deliberate entry point:
  - Java: package-private by default; `public` only for what other
    packages use.
  - Rust: private modules, with what other features need re-exported from
    the feature's `mod.rs`.
  - TypeScript: other features import only from the feature's `index.ts`,
    which exports only what they use. Exports between files of the same
    feature are fine.
  - Python: other features import only what the feature's `__init__.py`
    exposes; `_`-prefixed names stay internal.
- **Framework-imposed locations are the exception.** Where a framework
  requires a layout (Maven's `src/test/java`, a web framework's routes
  directory), follow it, and keep feature grouping inside it: tests mirror
  the feature packages.

## G11. Write idiomatic code

Use each language the way its experienced users do: its standard library,
established idioms and conventions, rather than patterns carried over from
another language. When unsure, work out what the idiomatic way is before
writing the code, and follow the idioms already used in the project.

Examples:
- Java: records for data carriers, streams where they read better than
  loops, `Optional` as a return type, try-with-resources.
- Python: comprehensions, context managers, `pathlib`, dataclasses,
  iterating directly instead of over indices.
- Rust: iterators over index loops, `?` for error propagation, `Option` and
  `Result` combinators, pattern matching, ownership instead of cloning.
- TypeScript: optional chaining and nullish coalescing, discriminated
  unions, `const` and immutable updates, `async`/`await` over raw promises.

**Precedence:** the explicit rules in these standards win where an idiom
conflicts with them. For example, Rust tests stay in separate files (RS4)
even though inline test modules are idiomatic, and Python functions get no
docstrings in applications (G6b).

## G12. Docs are clear, not exhaustive

Applies to READMEs and other Markdown docs, and to the description fields of
manifests and skills. Code comments stay with G6.

- **Clear, not exhaustive.** A README explains the module's purpose, how to
  use it, and the key concepts and decisions a reader can't see quickly in
  the code. It doesn't put the code into words: no walkthrough of every file,
  function or internal step. Steps the reader performs, such as installing,
  configuring and running, are usage.
- **Detail lives close to the code.** A subdirectory or module that needs
  more detail gets its own README, rather than the top-level README growing.
  What is unique to one file goes in its header comment (G6a).
- **Never a changelog.** No "now", "previously", "no longer", "added in",
  "was changed to" or lists of recent changes. Say what is true; history
  belongs in git, pull requests and issues. The words are only a signal:
  "the previous request" in a description of behaviour is not history.
- **Nothing that goes stale on every change.** No specific versions, except
  a minimum supported version stated as a requirement ("Python 3.12 or
  later"), and no counts of things that grow, such as reviewers, rules,
  skills, files or tests. Name the group instead: "the style reviewers", not
  how many there are. Numbers that are part of the behaviour, such as limits,
  timeouts and ports, are fine.

**Why:** docs that restate the code or record its history take longer to
read, drift out of date, and bury what the reader came for.

**Exceptions:** files whose purpose is history or a dated record (a
changelog or release notes file, a decision record), license texts, and
generated or vendored docs. Instructions written for an agent to follow (the
bodies of skills, agents and commands, `CLAUDE.md`) and the rule files they
load are not docs; their description fields are.

Bad:

```markdown
## Exporter

The exporter now writes Parquet (previously CSV). `export.py` calls
`load_rows`, then `to_batches`, then `write_file` for each batch. It has
14 tests.
```

Good:

```markdown
## Exporter

Writes each day's orders as Parquet for the analytics team. Run
`just export <date>`. Rows are written in batches so that memory stays flat
on large days.
```

## G13. Order code top-down in call order (the stepdown rule)

A file reads like a narrative: the public API comes first, and each public
function or method is followed by the private helpers it calls, in the order it
calls them, depth first.

- Public functions appear in the order a caller uses them: the order of the
  entry-point dispatch, or the main flow, when there is one.
- Read each entry point's body in source order. Each call is followed by that
  helper's complete subtree (the helpers it calls, and theirs, recursively)
  before the next call of the same body gets its helper. Siblings never
  interleave: with `a(); b();`, everything under `a` precedes `b`.
- Branches count as source order: the helpers of the first branch, with their
  subtrees, come before those of the next branch, in the order the branches
  are written.
- A second public function goes after the first one's whole helper tree,
  never between the first one and its helpers. It is followed by those of its
  own helpers that are not already above it.
- A helper called by several functions goes where its first caller, in this
  depth-first reading, places it. Later callers add nothing.
- Visibility does not change the order: `private`, package-private and
  `static` helpers follow the same rule as any other helper.
- **Exception:** a private utility goes at the bottom of the file. A
  function is a utility only when it is a leaf (it calls nothing else in the
  file) and at least three different functions in the file call it. A helper
  with fewer callers, or one that calls other functions in the file, is a
  shared helper and follows the rule above.
- **Test files** use this order instead of the two rules above for shared
  helpers and utilities:
  - Tests come first. Fields and setup methods, such as `@BeforeEach`, stay
    above them.
  - A helper used by one test goes directly below that test.
  - A helper used by several tests goes at the bottom of the file, however
    many call it, even if it calls other helpers.
  - Helpers used by several test files, or large enough to be their own
    concept (a set of fakes, G4), go in their own file.
  - A helper goes above the tests only where the language needs it defined
    before use, such as a Python function that builds the values for
    `@pytest.mark.parametrize`.
- Constants, types, imports and fields stay where the language expects them,
  at the top. In Java that means fields and constructors first, then each
  public method followed by its private helpers, rather than all public
  methods grouped together.
- Entry points the language puts at the bottom, such as Python's
  `if __name__ == "__main__":` block, stay there.

**Why:** the reader meets the high-level intent first and follows the calls
downward, and never has to hunt for a helper far from where it is used.

Bad (helpers in the opposite order from the calls, far from the caller):

```python
def _format_total(order): ...
def _format_header(order): ...

def render_receipt(order):
    return _format_header(order) + _format_total(order)

def render_summary(order): ...
```

Bad (the second public function sits between the first one and its helpers):

```python
def render_receipt(order):
    return _format_header(order) + _format_total(order)

def render_summary(order):
    return _format_header(order) + _format_count(order)

def _format_header(order): ...
def _format_total(order): ...
def _format_count(order): ...
```

Good (two public functions that share `_format_header`; the shared helper
stays under its first caller, and `render_summary` follows the whole
`render_receipt` tree):

```python
def render_receipt(order):
    return _format_header(order) + _format_total(order)

def _format_header(order): ...
def _format_total(order): ...

def render_summary(order):
    return _format_header(order) + _format_count(order)

def _format_count(order): ...
```

Bad (branches out of written order: `parse` calls `_parse_header` in the
first branch and `_parse_body` in the second, yet the second branch's whole
subtree, `_parse_body` with `_parse_row`, comes first):

```python
def parse(text):
    if text.startswith("#"):
        return _parse_header(text)
    return _parse_body(text)

def _parse_body(text):
    return [_parse_row(line) for line in text.splitlines()]

def _parse_row(line): ...

def _parse_header(text): ...
```

Good (the first branch's helper comes first; the second branch's helper
follows with its nested helper directly under it):

```python
def parse(text):
    if text.startswith("#"):
        return _parse_header(text)
    return _parse_body(text)

def _parse_header(text): ...

def _parse_body(text):
    return [_parse_row(line) for line in text.splitlines()]

def _parse_row(line): ...
```

## G14. Narrowest visibility by default

A function, method, type or constant that is not used outside its module or
class is private: through the language's construct, or through its convention
where the language has none. Widen visibility only when something outside
really uses the item, and only as far as that user needs.

**Why:** a small surface keeps a feature's entry points obvious (G10), and
the reader and G13 can tell which functions are entry points and which are
helpers.

- Check who uses an item with a search before making it public or leaving it
  unmarked.
- Tests do not count as users (G9): test through the public surface, and
  never widen an item, or strip its private marker, so a test can reach it.
- The language files give each language's form: `private` in Java, a leading
  `_` in Python, no `pub` in Rust, no `export` in TypeScript.

Bad (`format_header` is only called inside this module, yet looks like an
entry point):

```python
def render_receipt(order):
    return format_header(order) + _format_total(order)

def format_header(order): ...
```

Good:

```python
def render_receipt(order):
    return _format_header(order) + _format_total(order)

def _format_header(order): ...
```

## G15. Don't duplicate logic that already exists

Before writing a function, type or behaviour, search for one that already
does the job: in the repository, in the language's standard library and in
the project's dependencies (G11). Search for what the code does, not only
for the name you would give it.

Not acceptable:
- Reimplementing a function, type or behaviour that already exists in the
  repository, under the same name or another one, written the same way or
  differently.
- Hand-rolling what the standard library or a dependency the project already
  has provides.
- Two features growing the same logic separately.

**Why:** copies drift apart. A fix or rule change made in one misses the
others, and the reader cannot tell whether their differences are deliberate.

To fix it, use what exists. When two features need the same logic, follow
G10: the feature that owns the concept exposes it through its small surface,
or the logic becomes a feature of its own, named for its concept. Never move
it into a `utils` or `common` grab bag.

**Not duplication:** code that looks alike but expresses different rules,
which can change independently. Two fees that are each a capped percentage
are two business rules; merging them couples things that only happen to look
alike today. Likewise, don't replace code with an existing function that
behaves differently in a case the caller can hit.

Bad (`format_amount` in `money/` already does this, and `Counter` counts):

```python
def _render_price(minor_units):
    whole, fraction = divmod(minor_units, 100)
    return "$" + f"{whole:,}" + "." + str(fraction).zfill(2)

def _tally_statuses(orders):
    tally = {}
    for order in orders:
        if order.status not in tally:
            tally[order.status] = 0
        tally[order.status] += 1
    return tally
```

Good (call `format_amount(order.total_cents)` where `_render_price` was
needed):

```python
from collections import Counter

from shop.money import format_amount

def _tally_statuses(orders):
    return Counter(order.status for order in orders)
```

## G16. Avoid deep nesting

Keep nesting shallow inside a function: at most two levels of nested blocks,
and in a longer function prefer one. The function body is level zero, and each
`if`, loop, `try`, `with`, `match` or closure block adds one. An `else`,
`else if`, `catch` or `match` arm stays at the level of its statement.

Fix it with, in order of preference:
1. guard clauses and early returns or `continue`;
2. extracting the inner block into a well-named function (G1);
3. the language's idioms that flatten code, such as comprehensions, iterator
   chains or `?`.

**Why:** each level is one more condition the reader has to keep in mind to
understand the innermost line.

**Exception:** some loops, especially complex ones, can't be flattened without
hiding what they do. A third level is acceptable when every fix would make the
code harder to follow.

Bad (three levels):

```python
def send_reminders(accounts):
    for account in accounts:
        if account.is_active:
            for invoice in account.overdue_invoices:
                send_reminder(account.email, invoice)
```

Good:

```python
def send_reminders(accounts):
    for account in accounts:
        if account.is_active:
            _remind_of_overdue_invoices(account)

def _remind_of_overdue_invoices(account):
    for invoice in account.overdue_invoices:
        send_reminder(account.email, invoice)
```

---

## G17. Avoid negation operators in conditions

Don't negate with `!` or `not`. Negative logic is harder to read, and the
operator is easy to miss. Say the negative in a name instead.

Bad:

```java
if (!isSupported(feature)) {
    reject(feature);
}
```

Good:

```java
if (isUnsupported(feature)) {
    reject(feature);
}
```

- **Call a negatively named predicate** when the negative case is needed:
  `isNotSupported`, `isUnsupported`, `hasNoValue`, `isNotBlank`. These are
  good names. Prefer one that already exists (such as Apache Commons
  `isNotBlank`) over writing one.
- **Put the operator only in a small named predicate whose whole body is
  the negation,** of your own positive predicate or of a library call:
  `return !isSupported(feature);`,
  `return !SUPPORTED_FEATURES.contains(feature);`.
  Everywhere else, call that predicate. When your own positive twin exists,
  the negative one delegates to it, so one implementation defines the rule.
- **Never negate a negative:** `!isNotSupported(x)` is `isSupported(x)`.
- **Swap the branches** of an `if`/`else` whose condition is negated.
- **Exceptions,** where the language has no cleaner form:
  `!(object instanceof Type)`, and comparisons such as `num != 0`,
  `is not None` and `not in`. Negation should still be rare.

---

## G18. Keep fields, constructor parameters and assignments in one order

Fields set from constructor parameters come first, in the order of those
parameters, and the constructor assigns them first, in that same order.
Everything else (derived or internally created fields, their assignments, and
parameters that are not stored) comes after. Static fields and constants are
exempt; keep them together, usually at the top of the class, apart from the
instance fields.

Bad:

```java
class Invoice {
    private final List<String> notes = new ArrayList<>();
    private final Clock clock;
    private final Customer customer;
    private final Money amount;

    Invoice(Customer customer, Money amount, Clock clock) {
        this.amount = amount;
        this.clock = clock;
        this.customer = customer;
    }
}
```

Good:

```java
class Invoice {
    private final Customer customer;
    private final Money amount;
    private final Clock clock;
    private final List<String> notes = new ArrayList<>();

    Invoice(Customer customer, Money amount, Clock clock) {
        this.customer = customer;
        this.amount = amount;
        this.clock = clock;
    }
}
```

- **Stored parameters set the order.** Declare their fields and write their
  assignments in the order of the parameters. Fix a mismatch by moving the
  fields and assignments, not the parameters, which would break callers.
- **Other fields and assignments come after.** Fields assigned in the
  constructor are declared in the order they are assigned, so a field that
  needs another comes after it.
- **A parameter that is not stored** (used only to build another member) goes
  after every stored parameter, as far as the language allows: a required
  parameter still comes before optional ones. Apart from that it is ignored, as
  if it were not there. Moving it changes the signature, so update the callers.
- **With several constructors,** check the one that assigns the fields, not
  the ones that delegate to it.
- **Nothing to check** where the language declares fields and parameters
  together: Java records, TypeScript parameter properties, Python
  dataclasses.

**Why:** one order lets the reader check a constructor against its fields at
a glance, and a missing or duplicated assignment stands out.

---

## G19. Prefer static methods without instance state

A method that uses no instance state and calls no instance method is static,
private helpers included.

Bad (`roundedCents` uses no field, yet looks as if it depends on the invoice):

```java
class Invoice {
    private final Money amount;

    Invoice(Money amount) {
        this.amount = amount;
    }

    Money total() {
        return Money.ofCents(roundedCents(amount.cents()));
    }

    private long roundedCents(long cents) {
        return (cents + 5) / 10 * 10;
    }
}
```

Good:

```java
class Invoice {
    private final Money amount;

    Invoice(Money amount) {
        this.amount = amount;
    }

    Money total() {
        return Money.ofCents(roundedCents(amount.cents()));
    }

    private static long roundedCents(long cents) {
        return (cents + 5) / 10 * 10;
    }
}
```

- **Exempt: methods that are called through the instance.** An override or
  interface implementation, a method meant to be overridden, and a method a
  framework calls on an instance (a Spring `@Bean` method, a web handler, a
  JUnit test).
- **Exempt: public methods of an injected service.** Callers depend on the
  instance, so that another implementation can take its place.
- **Other languages:** Python and TypeScript often prefer a plain function
  (see their language files). Rust is not covered.

**Why:** a static method cannot read or change the object, so the reader
needs to check less, and the method can be called without one.
