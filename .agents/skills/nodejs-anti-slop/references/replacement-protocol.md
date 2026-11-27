# Replace-and-Retire Protocol (RRP) — mandatory for code-modifying modes

## Authority and scope

- AUDIT: **never** modify or delete files. Inventory duplication and recommend a replacement/removal plan only.
- IMPLEMENT: **edit the existing authoritative implementation** whenever it serves the requirement. Adding files requires a new responsibility or a justified boundary, never a shadow copy of existing behavior.
- REFACTOR / explicit replacement: the request authorizes deleting **verified, superseded code files within scope**, after safe migration and validation. Do not require a second generic approval for clearly obsolete project code. If a file has independent callers, deployment uses, user modifications, or ambiguous ownership, keep it and describe the blocker rather than guessing.
- Never delete user data, databases, migrations already applied, secrets, uploads, lockfiles, generated assets with unknown ownership, unrelated files, or uncommitted user work merely because they look unused. Treat external contracts and versions as potential live consumers.
- Do not run broad destructive commands (`rm -rf`, `git clean -fdx`, `git reset --hard`) as a shortcut. Use scoped file removal only.

## Hard rules

1. **One responsibility, one authoritative implementation.** No `*_new`, `*_fixed`, `*_v2`, `*_final`, duplicated `service/handler/controller`, parallel routes, competing scripts or legacy exports as an easy escape from understanding old code.
2. **Inventory before creation.** Search filenames, symbols, imports, routes, dependency injection, startup wiring, feature flags, build targets, CLI scripts, tests, README references, package manifests and generated registration. Distinguish implementations that intentionally coexist for compatibility.
3. **Prefer in-place edits.** A new module must represent a truly new component/boundary. If a new path replaces an old path, record `old -> new` before writing.
4. **Prove equivalence.** Record contract, invariants, failure and cancellation behavior, public API, persistence semantics, permissions, observability, performance/resource implications, and relevant tests. Preserve behavior unless change authorized.
5. **Migrate every consumer.** Update imports, re-exports, module declarations, DI bindings, runtime registrations, routes, background jobs, CLI entrypoints, build/package scripts, config, tests and docs. Check dynamic references; grep is necessary but not sufficient.
6. **Retire superseded files.** For verified one-to-one replacement, delete old code file after migrating consumers; use version control (`git rm -- <path>` for tracked files) or a scoped removal. Do not leave forwarding compatibility shims unless a verified compatibility requirement exists; when retained, name owner and removal criterion.
7. **Remove residue.** Clean unused exports, test doubles, dependencies, redundant environment keys, old feature flags, dead tests, duplicate route registrations and abandoned code paths. Keep authoritative historical migrations and legal/audit records.
8. **Validate after deletion.** Run project-specific format/lint/type/build/tests and one integration/contract test of the replaced behavior; check resource/error paths. Search old path/symbol/route names, inspect git diff and status. If a check cannot run, report it; never claim completion from source edits alone.
9. **Never delete to make a check pass.** Do not remove tests, guards, or security checks to silence failure. Preserve working safeguards even if they appear repetitive.
10. **No hidden parallel implementation.** If staged migration requires coexistence, document explicit routing/feature choice, removal date or condition, and tests that prove one implementation is authoritative at a time.
11. **No unrelated formatting or renaming.** Keep the change reviewable. When output grows substantially, explain why and show retired lines/files; LOC is not a target.
12. **Report the lifecycle.** Finish with added, modified, moved, deleted and retained-for-compatibility files; tests executed; unresolved references; and remaining uncertain dependencies.

## Required file replacement ledger

Record the replacement plan in your working notes before changing code. You can include it in the final report. For a larger migration, you can check a temporary JSON ledger with `tools/replacement_guard.py`, an optional tool in the [source repository](https://github.com/Sujitsarkar16/anti-slop-skills).

| Responsibility | Current authoritative path | Action | New authoritative path | References/registrations to migrate | Deletion verdict |
|---|---|---|---|---|---|
| Example: billing HTTP route | src/routes/billing-old.ts | replace | src/routes/billing.ts | router, tests, OpenAPI, deployment | DELETE after verification |
| Example: job persistence | src/jobs/store.ts | edit-in-place | same path | callers, DB contract | KEEP |

Use `DELETE` only when consumers are migrated and no external contract requires retention. Otherwise use `KEEP (reason + removal condition)`.

## Execution sequence

1. `git status --short` (respect existing user changes); read existing implementation first.
2. Find alternatives: `rg -n '<symbol|route|file-stem>' .` and search manifests/startup wiring. If `rg` absent, use repo-native search.
3. Define invariants and baseline tests before changing behavior.
4. Make **in-place updates** first; if moving, create new authoritative file and migrate **all** consumers.
5. Delete verified superseded source files and remove stale registrations/exports/dependencies; **never** delete uncertain resources.
6. Run format/lint/type/build/test and specific failure/contract tests that exist, record actual output.
7. Search for the old implementation and check `git diff --name-status`, `git diff --check`, `git status --short`; inspect whether new code duplicated rather than replaced old behavior.
8. If ambiguity remains, leave old code intact, mark `BLOCKED` and say why; do not falsely report duplicate-free completion.

## Language-specific reference traps

- **Rust:** Check `mod` declarations, `pub use`, feature-gated modules, workspace members, build.rs, tests, benches, binary entrypoints, generated code and external crate APIs. Do not remove migrations or serialized schemas without migration policy.
- **Node.js:** Check router and middleware registration, event handlers, queue consumers, package `exports`, npm scripts, CommonJS `require`, ESM `import`, dynamic imports, cron/background workers, process manager configs and API clients.
- **TypeScript:** Check barrel `index.ts`, path aliases, `tsconfig` references, declaration files, generated clients, decorators/DI registration, public exported types, schema validators, bundler import conventions and JS runtime behavior. Types alone do not prove runtime compatibility.
- **Python:** Check entry points, imports, `__init__.py` re-exports, reflection/importlib, FastAPI routes, Celery/workers, setup entry points, test fixtures, CLI registrations and service deployment wiring.

## Replacement-specific verification gates (hard-fail)

- An old and new active implementation both remain without an explicit documented staged migration.
- A code file replaced by a new one is still present even though it has no remaining consumers and no compatibility purpose.
- A deleted file is still referenced by route registration/import/config/build scripts.
- The implementation changes success/failure or security boundaries without authorized behavior change.
- Baseline or regression failures are hidden, or the agent claims tests passed without running them.

## Example of reporting

```text
Replacement: src/old_worker.rs -> src/worker.rs
Modified: src/main.rs, src/queue.rs, tests/worker.rs
Deleted: src/old_worker.rs (all imports migrated; no feature-gated references found)
Retained: db/migrations/202502...sql (historical migration; not replaceable)
Validation: cargo fmt --check [pass], cargo test [pass], cargo clippy [pass]
Unverified: external plugin loaded by path at runtime [needs owner confirmation]
```
