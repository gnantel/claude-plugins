# TypeScript Standards

Extends `general.md`. Tooling: `pnpm`, Biome (format + lint),
`tsc --noEmit`, `vitest`.

## TS1. File header comment (G6a)

Every source file starts with a block comment stating its purpose.

```ts
/** Builds the checkout summary shown before payment. */
```

TSDoc on exported items follows G6b: only for the public API of a library
package. In applications, do not add it.

## TS2. Function length (G3)

Hard max 50 lines per function or method. This includes React components:
a long component is an orchestrator (G2) and should delegate to smaller
components and hooks.

## TS3. Predicates (G7)

Extract to small `isX` / `hasX` / `canX` functions, including `.filter()` and
`.find()` callbacks and JSX conditionals.

```ts
// Bad
{user && user.plan !== "free" && user.hasVerifiedEmail && <ExportButton />}

// Good
{canExport(user) && <ExportButton />}
```

## TS4. Tests (G8, G9)

- Tests live in separate `*.test.ts` files, by default in a `tests/` folder
  inside the feature (`tests/Foo.test.tsx`). A project that already keeps
  tests beside their module keeps doing so: its convention wins. Never put
  test code in a production module.
- Do not `export` a function only so a test can import it. Test through the
  module's real exports, or move the logic into its own module where exporting
  it is legitimate.
- No test-only parameters, flags or `process.env.NODE_ENV === "test"`
  branches in production code.
- Prefer injecting dependencies (pass a client, clock or store) over
  `vi.mock` of internal modules when the design allows it.

## TS5. Do not export unless used elsewhere (G14)

- A function, type or constant used only inside its file is not exported.
  Export only what other files import.
- Class members that only their class uses are `#private` or `private`.
- Never export an item so a test can import it (G9, TS4).

## TS6. Field order (G18)

Declare class fields set from constructor parameters first, in the order of the
parameters, and assign them first in that order. Parameter properties
(`constructor(private x: X)`) declare the field and the parameter together:
nothing to check.

## TS7. Methods without instance state (G19)

A method that uses neither `this` nor `super` is a function in the same module when only
that file needs it, otherwise `static`. Overrides and methods a framework
calls on an instance are exempt.
