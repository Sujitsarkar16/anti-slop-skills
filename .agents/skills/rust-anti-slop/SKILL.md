---
name: rust-anti-slop
description: Audit, implement, and refactor Rust crates, Tokio applications, Axum and Actix services, workers, and CLIs. Use for error handling, cancellation, concurrency, and duplicate implementations. Keep audits read-only and retire superseded code after verifying its callers.
license: MIT
---

# Rust Anti-Slop — Senior Engineering Standard

## Goal and scope

This skill is an engineering-quality reviewer and coding guardrail, **not an AI-authorship detector**. Applicable to: Rust crates, Tokio applications, Axum/Actix services, workers, CLI tools and libraries. Find actionable defects and unnecessary complexity; do not make style/LOC a proxy for engineering competence.

## Modes and authorization

- **AUDIT (default):** Read-only. Inspect and report with `path:line`, evidence, severity and confidence. Never edit or delete.
- **IMPLEMENT:** User asks to write/extend code. Search for the existing owning implementation first; **modify that file** rather than creating another implementation. New files require a real new responsibility.
- **REFACTOR:** User explicitly requests changes/cleanup/fixes. Make behavior-preserving changes within scope and **delete verified superseded files** after consumers move. Do not silently rewrite public behavior.
- If user requests audit + fixes, audit first, then correct the authorized scope. Respect uncommitted changes and non-code assets. Do not remove applied migrations, user data, generated output without identified source, or files whose ownership is uncertain.

## Mandatory file replacement protocol

**For every IMPLEMENT or REFACTOR task read and obey [`references/replacement-protocol.md`](references/replacement-protocol.md).** It defines the inventory, replacement ledger, migration of imports/routes/registrations, safe deletion, proof, and failure gates. This requirement takes precedence over the convenience of adding new modules.

**Hard invariant: one active authoritative implementation per responsibility, unless a documented compatibility/versioning requirement justifies coexistence.** No `*_v2`, `*_new`, `*_fixed`, duplicate handlers, duplicate service files, or parallel worker implementations as a default solution. In REFACTOR, once the old implementation is truly obsolete and all callers migrated, remove the old code file—not just deprecate it in a comment. If ownership or external consumers are unknown, do not delete: explain the blocker.

## Core workflow

1. Read repository instructions, manifests, build and test config. Discover entry points, imports and symbols. Inspect `git status --short` and recent diffs when relevant.
2. Define domain invariants, error/cancellation semantics, data formats, public contracts and concurrency ownership before calling anything slop.
3. Map a coherent code domain (typically 10–15 related files, but trace cross-file execution paths regardless of count).
4. Run applicable deterministic checks (below), recording actual results and missing tools. Never claim a check ran when it did not.
5. Examine the rules below. For each candidate distinguish **symptom**, **demonstrated harm**, **legitimate reason**, **minimal remedy**, **regression proof**.
6. In AUDIT, issue a prioritized report; in IMPLEMENT/REFACTOR, use the replacement ledger and change only the authorized responsibility.
7. After code changes migrate every consumer, retire obsolete files, and run build/tests with runtime/error and concurrency paths where relevant. Search for the old symbols and inspect the final diff.

## Automated diagnostics — adapt to repo conventions

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace
cargo tree -d
```
Do not mechanically force `--all-features` if mutually exclusive features are documented; test supported matrices. Use the repository's pinned toolchain and config. Clippy lints are leads, not proof that all clone, unwrap, mutex, trait or unsafe uses are wrong.

## 34 slop-detection rules (RS01–RS34)

**Treat every match as a hypothesis until you inspect context.** The answer to “why is it needed?” matters more than appearances.

- **RS01 Crate-per-feature sprawl:** Signal: Microcrates add build/workspace overhead without independent ownership or reuse. Legitimate exception: Workspace boundary is real and stable. Remedy/verification: Coalesce related modules; verify workspace/CI.
- **RS02 Trait-per-single-struct:** Signal: A trait only delegates to one implementation and hides obvious behavior. Legitimate exception: Useful external contract or DI/test seam. Remedy/verification: Use concrete type until variation is real.
- **RS03 Unnecessary dynamic dispatch:** Signal: Box<dyn Trait> everywhere without polymorphic runtime need. Legitimate exception: Plugin boundary or runtime dispatch necessary. Remedy/verification: Prefer concrete type or generic where materially simpler.
- **RS04 Macro overreach:** Signal: Custom macros encode normal functions and obscure diagnostics. Legitimate exception: Macro solves a real syntax/boilerplate constraint. Remedy/verification: Replace with ordinary functions/types where possible.
- **RS05 Borrow-checker clone spraying:** Signal: clone()/to_owned() added repeatedly to silence lifetime/ownership problems. Legitimate exception: Independent ownership is genuinely required. Remedy/verification: Trace ownership; borrow or move appropriately, profile hot path.
- **RS06 Arc<Mutex<T>> by default:** Signal: Shared synchronization around otherwise single-owner state. Legitimate exception: Actual cross-thread shared mutation. Remedy/verification: Move to ownership/message passing or scoped synchronization.
- **RS07 Lock held across await:** Signal: std::sync::Mutex guard or other blocking lock held during async suspension. Legitimate exception: Proven safe constrained usage with correct semantics. Remedy/verification: Reduce critical section; assess async-aware synchronization.
- **RS08 Async blocking operations:** Signal: Blocking IO, thread::sleep, CPU work or std sync operations in async tasks. Legitimate exception: Short startup-only use or explicitly offloaded. Remedy/verification: Async alternatives/spawn_blocking with bounded concurrency.
- **RS09 Detached tokio::spawn:** Signal: Spawned work loses error, cancellation, completion or shutdown ownership. Legitimate exception: Explicit supervisor owns task handles. Remedy/verification: Track JoinHandle and cancellation/shutdown policy.
- **RS10 Unbounded channels and fan-out:** Signal: Unbounded mpsc or task spawning admits unlimited backlog. Legitimate exception: Capacity cannot grow unbounded by design. Remedy/verification: Bound capacity and define overload/backpressure.
- **RS11 Nested runtime construction:** Signal: New Tokio runtime or block_on created inside request/workflow handlers. Legitimate exception: Dedicated bridge with documented ownership. Remedy/verification: Reuse owning runtime and proper runtime boundary.
- **RS12 Deadlock-prone lock order:** Signal: Multiple Mutex/RwLock guards acquired in inconsistent order. Legitimate exception: Lock ordering formally guaranteed. Remedy/verification: Define order, narrow locks, add concurrency test.
- **RS13 Panic on recoverable failure:** Signal: unwrap/expect in parsing, external IO, API or worker paths. Legitimate exception: Invariant is guaranteed, tests/examples, fatal startup configuration. Remedy/verification: Use Result with context and explicit terminal behavior.
- **RS14 Error context erasure:** Signal: map_err(|_| ...) / .ok() discard causes and retry classification. Legitimate exception: Error deliberately hidden at trust boundary. Remedy/verification: Preserve source and domain error variants.
- **RS15 False defaults for failures:** Signal: unwrap_or_default turns missing/failed required data into normal output. Legitimate exception: Default is valid by contract. Remedy/verification: Represent missing/failure explicitly and test state transition.
- **RS16 Misused unsafe:** Signal: unsafe used to bypass ownership/Send/Sync without documented invariants. Legitimate exception: Proven necessary FFI or low-level implementation. Remedy/verification: Remove or constrain unsafe, document and test invariants.
- **RS17 Unchecked FFI lifetime:** Signal: Raw pointers or extern interfaces used without ownership/lifetime contracts. Legitimate exception: Well-specified FFI with audits. Remedy/verification: Wrap boundary in safe API with safety proof.
- **RS18 Shadow state caches:** Signal: Same authoritative state duplicated in Mutex, static, DB and cache. Legitimate exception: Coherent cache with explicit invalidation. Remedy/verification: Identify source of truth; test invalidation.
- **RS19 Excessive String allocation:** Signal: Eager format!, to_string, collect, to_vec in hot paths without need. Legitimate exception: Ownership boundary or measured profile justifies it. Remedy/verification: Borrow/stream only when simpler and measurable.
- **RS20 Double-collect pipelines:** Signal: Iterators collect intermediate vectors repeatedly before final output. Legitimate exception: Data reuse/algorithm requires materialization. Remedy/verification: Stream iterators where it helps, measure allocations.
- **RS21 Blanket clippy allowances:** Signal: #![allow(clippy::all)] or broad lint suppression hides actionable warnings. Legitimate exception: Narrow justified exceptions. Remedy/verification: Remove global suppression; justify scoped lint allowances.
- **RS22 Feature flag permutation maze:** Signal: Features yield contradictory or untested compilation/runtime states. Legitimate exception: Public library feature surface is intentional. Remedy/verification: Reduce flags, test supported combinations.
- **RS23 Duplicate DTO/domain models:** Signal: Repeated structs mapping same entity across modules without meaningful boundary. Legitimate exception: Transport/persistence distinction justified. Remedy/verification: Centralize contract or explicit conversion mapping.
- **RS24 Serde implicit drift:** Signal: Serialization rename/default/optional rules disagree across API and persistence. Legitimate exception: Versioned formats intentionally differ. Remedy/verification: Pin schema, migrations and compatibility tests.
- **RS25 Error-enum explosion:** Signal: Many nearly identical error enums and From impls with little domain value. Legitimate exception: Caller needs typed recovery categories. Remedy/verification: Consolidate at useful layer, preserve error causes.
- **RS26 Everything is anyhow:** Signal: Generic error payload hides programmatically required failure distinctions. Legitimate exception: CLI/executable top-level reporting boundary. Remedy/verification: Typed recoverable errors; context at outer layers.
- **RS27 Transaction leakage:** Signal: Commit, queue ack and state transition orders allow inconsistent durable state. Legitimate exception: Explicit saga/outbox compensates correctly. Remedy/verification: Define transaction and idempotency tests.
- **RS28 No cancellation cleanup:** Signal: Drops/aborts leave partial files, tasks, locks or inconsistent state. Legitimate exception: Durable recovery resumes safely. Remedy/verification: Test cancellation and cleanup/recovery.
- **RS29 Sync/async dependency duplication:** Signal: Two nearly identical client paths or workers for sync/async without intent. Legitimate exception: Separate runtimes/consumers justified. Remedy/verification: Unify shared domain rules and keep boundaries explicit.
- **RS30 Versioned module leftovers:** Signal: old.rs/new.rs/v2.rs coexist without a documented active-owner decision. Legitimate exception: Real versioned public API or migration. Remedy/verification: Migrate mod/pub use/registrations and retire old file.
- **RS31 Cargo dependency duplication:** Signal: Extra crates or parallel versions added when existing dependency suffices. Legitimate exception: Version mismatch unavoidable. Remedy/verification: Inspect cargo tree -d and prune unused dependencies carefully.
- **RS32 Success-shaped errors:** Signal: Worker/service returns Ok but required downstream operation failed. Legitimate exception: Defined partial-success state exists. Remedy/verification: Use explicit outcomes and failure propagation.
- **RS33 Misleading compile-only tests:** Signal: Only type-check tests exist for jobs, concurrency, persistence. Legitimate exception: Pure type-level crate intentionally limited. Remedy/verification: Add behavior/failure/crash-point tests.
- **RS34 Premature pinning/lifetime complexity:** Signal: Pin<Box<...>>, complex lifetimes or self-referential constructs mask simple ownership. Legitimate exception: Needed stream/future or FFI invariants. Remedy/verification: Simplify ownership and document reason for advanced pattern.


## Cross-file change and removal checklist

- Runtime/library API, `mod` declarations, `pub use`, conditional compilation, build scripts, features, Cargo workspace members and dependencies.
- Tokio tasks, join handles, cancellation, lock ordering, channel capacity and shutdown.
- Serde/schema or persisted format contracts and applied migrations.
- Crate boundaries (external consumers may not be visible to `rg`).

Also check source-level duplicates **and runtime duplicates** (two routes/workers registered for the same responsibility). A file may be statically referenced nowhere but loaded dynamically: before deletion verify startup paths, tests, deployment manifests, feature flags, and plugin/config entrypoints. If safe replacement cannot be proved, keep the file and clearly mark it **BLOCKED FOR REMOVAL**. Do not call the repository duplicate-free.

## Severity / evidence standard

- **CRITICAL:** Credible data-loss/security/cross-tenant violation or irreversible corruption.
- **HIGH:** Silent failure, broken async/concurrency, duplicate side effect, production outage or unbounded resource use.
- **MEDIUM:** Demonstrable maintainability, correctness edge-case, resource or testing weakness.
- **LOW:** Local clarity/duplication improvement with limited impact.
- **Confidence:** `Confirmed` (proved/reproduced) / `Supported` (strong cross-file evidence) / `Heuristic` (symptom only). Severity and confidence are separate.

Do not fabricate file paths, successful builds, metrics, causation, or evidence of human/AI authorship. For high-risk findings, trace a caller and a downstream effect, and give a concrete failure case.

## Required output format

```text
Scope: paths/modules reviewed; public/async/DB boundaries; tests/lints actually run
Findings:
- [RULE] path:line — severity | confidence
  Symptom -> violated invariant -> demonstrated consequence
  When acceptable -> smallest verified remedy -> test
Replacement ledger (if code was modified):
- responsibility | old file | edit-in-place / move / retire | new file
- modified: ...
- deleted: ... (proof of migrated references)
- retained: ... (external contract, unverified dynamic use, or user changes)
Validation: commands + pass/fail/not-run; old-symbol search; git diff check
Residual risks: unknown external consumers, migrations, unrun tests
```

## Exit gates

- [ ] All applicable 34 rules considered, without manufacturing findings.
- [ ] No AUDIT-mode edits.
- [ ] When writing code: old owner searched first, no shadow implementation created.
- [ ] For replacement: every known consumer migrated; superseded code file removed when safe; exceptions explicitly justified.
- [ ] `git diff --name-status` and old-symbol/route search inspected.
- [ ] Relevant compile/type/lint/build/tests (including failure behavior) run or accurately marked unavailable.
- [ ] Existing user changes, applied migrations, security and recovery safeguards preserved.
