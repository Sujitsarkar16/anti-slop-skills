---
name: nodejs-anti-slop
description: Audit, implement, and refactor JavaScript in Node.js services, HTTP APIs, queues, workers, and CLIs. Use for duplicate routes, unhandled promises, stream errors, and shutdown or lifecycle defects. Keep audits read-only and retire superseded code after verifying its callers.
license: MIT
---

# Node.js Anti-Slop — Senior Engineering Standard

## Goal and scope

This skill is an engineering-quality reviewer and coding guardrail, **not an AI-authorship detector**. Applicable to: Node.js JavaScript services, HTTP APIs, queues, workers, CLIs and backends. Find actionable defects and unnecessary complexity; do not make style/LOC a proxy for engineering competence.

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
npm run lint --if-present
npm test --if-present
npm run build --if-present
node --test  # Only if repository is configured to use the built-in test runner
```
Use the lockfile's package manager (npm/pnpm/yarn) and existing scripts; `--if-present` returning zero means the script may not have run, so record that fact. Inspect supported Node versions (`engines`, `.nvmrc`, CI, deployment). ESLint and dependency scanners are optional where configured.

## 36 slop-detection rules (NJ01–NJ36)

**Treat every match as a hypothesis until you inspect context.** The answer to “why is it needed?” matters more than appearances.

- **NJ01 Duplicate HTTP routes:** Signal: Old and new handler both registered or shadowed by route order. Legitimate exception: Explicit versioned API path with compatibility requirements. Remedy/verification: Trace router registration, consolidate and delete old handler.
- **NJ02 Middleware stacking:** Signal: Excess middleware duplicates auth, parsing, logging and error translation. Legitimate exception: Clear composable policy enforcement. Remedy/verification: Remove redundant middleware and verify ordering.
- **NJ03 Controller-service-repository pass-through:** Signal: Each layer forwards args without owning decisions. Legitimate exception: Useful transaction, access control or portability boundary. Remedy/verification: Collapse no-value layers and update consumers.
- **NJ04 Mixed module systems:** Signal: CJS and ESM shadow versions with divergent runtime/package exports. Legitimate exception: Deliberate published dual-package support. Remedy/verification: Choose canonical module format, check package exports.
- **NJ05 Unawaited promise:** Signal: Async operation started but result/catch/shutdown not owned. Legitimate exception: Deliberate supervised background task. Remedy/verification: Await or register supervised task with failure handling.
- **NJ06 catch-and-continue:** Signal: Catch logs and returns success/undefined after failure. Legitimate exception: Optional side effect with defined fallback. Remedy/verification: Propagate typed failure/status and test caller.
- **NJ07 Promise chains with duplicate catch:** Signal: Handlers catch and rethrow repeatedly, causing double logging. Legitimate exception: Boundary attaches useful context. Remedy/verification: Centralize at meaningful boundary.
- **NJ08 Blocking event loop:** Signal: readFileSync, execSync, huge JSON.parse, sync crypto or CPU loops on request path. Legitimate exception: Startup-only work or offloaded worker. Remedy/verification: Use async/worker where supported and measure event-loop latency.
- **NJ09 Unbounded Promise.all:** Signal: Maps large user dataset to unlimited concurrent requests/DB calls. Legitimate exception: Bounded batch with proved size cap. Remedy/verification: Add explicit concurrency limit and overload policy.
- **NJ10 Eager full-file buffering:** Signal: Large upload/download read into Buffer or memory rather than streamed. Legitimate exception: Explicit small size cap. Remedy/verification: Use stream pipeline and bounded memory.
- **NJ11 Broken stream error handling:** Signal: pipe() chain ignores errors and cleanup/backpressure. Legitimate exception: Manually managed stream lifecycle proven. Remedy/verification: Use pipeline/finished and cancellation semantics.
- **NJ12 Timeout without cancellation:** Signal: setTimeout/HTTP timeout fires but in-flight work continues. Legitimate exception: Operation deliberately must continue. Remedy/verification: Use AbortSignal where supported; cleanup aborted resources.
- **NJ13 Leaked listeners:** Signal: Per-request .on() listeners accumulate without once/removeListener. Legitimate exception: Process-lifetime listener by design. Remedy/verification: Remove on completion/error and test repeated calls.
- **NJ14 Orphan timers:** Signal: setInterval and timers survive requests, tests, reloads or shutdown. Legitimate exception: Process-lifetime job managed explicitly. Remedy/verification: Own and clear timers; define lifecycle.
- **NJ15 No graceful shutdown:** Signal: Process terminates while queues/HTTP/DB jobs are in flight. Legitimate exception: Platform force-kill only and replay safety proven. Remedy/verification: Stop intake, drain bounded jobs, close resources.
- **NJ16 In-memory critical queue:** Signal: Jobs or retries exist only in process memory but are treated as durable. Legitimate exception: Best-effort ephemeral tasks acceptable. Remedy/verification: Persist work or clarify durability SLA.
- **NJ17 Global mutable tenant state:** Signal: Singleton/request context leaks across users and async requests. Legitimate exception: Immutable shared process config. Remedy/verification: Explicit request context and tenant isolation tests.
- **NJ18 Auth applied after side effects:** Signal: Route accesses protected data/mutates before auth and authorization. Legitimate exception: Public endpoint is intended. Remedy/verification: Authorize before sensitive side effects.
- **NJ19 Schema validation illusion:** Signal: Runtime input cast/coerced without validating properties. Legitimate exception: Trusted internal typed boundary. Remedy/verification: Validate untrusted data, reject malformed requests.
- **NJ20 Prototype-polluting merge:** Signal: Untrusted objects merged directly into config or prototypes. Legitimate exception: Keys filtered and schema-validated. Remedy/verification: Use safe validation and explicit assignments.
- **NJ21 Shell concatenation:** Signal: User data interpolated into shell command or dangerous spawn options. Legitimate exception: Trusted fixed commands. Remedy/verification: Use parameterized spawn arguments and allowlists.
- **NJ22 Path traversal:** Signal: User supplied filename joined without checking containment. Legitimate exception: Trusted server-derived path. Remedy/verification: Normalize and enforce root containment/permissions.
- **NJ23 Retry without idempotency:** Signal: Automatic retries repeat payments/job writes/notifications. Legitimate exception: Target operation idempotent by contract. Remedy/verification: Stable keys, bounded retryable error set and backoff.
- **NJ24 Ack before durable commit:** Signal: Message is acknowledged before results/records are committed. Legitimate exception: At-most-once semantics explicitly accepted. Remedy/verification: Correct ordering, transactions/outbox, replay tests.
- **NJ25 Check-then-insert race:** Signal: Duplicate jobs/records created under concurrent requests. Legitimate exception: DB uniqueness/atomicity closes race. Remedy/verification: Add atomic constraint/upsert and test concurrency.
- **NJ26 Client-per-request:** Signal: New DB client/HTTP agent created for every operation without cleanup. Legitimate exception: Short-lived CLI process or deliberate isolation. Remedy/verification: Reuse lifecycle-owned pool/client where appropriate.
- **NJ27 Env fallback hides broken deployment:** Signal: Missing required env defaults to dev URL, secret or success mode. Legitimate exception: Explicit local-development-only contract. Remedy/verification: Validate required config at startup and fail appropriately.
- **NJ28 Duplicate configuration systems:** Signal: dotenv + homemade config + framework config override one another. Legitimate exception: Layering has documented precedence. Remedy/verification: One validated source of truth, test env precedence.
- **NJ29 Mega utility directory:** Signal: Unrelated domain rules dumped into utils/common/helpers. Legitimate exception: True shared cross-domain primitives. Remedy/verification: Move rules to owning domain, avoid unnecessary modules.
- **NJ30 Regex / JSON denial-of-service:** Signal: Unbounded regex or huge parse of attacker-controlled input blocks runtime. Legitimate exception: Strict size limits and safe patterns. Remedy/verification: Bound input, detect catastrophic regex, stream where needed.
- **NJ31 Error HTTP response mismatch:** Signal: 200/202 returned for failed required work; 500 for client failures. Legitimate exception: Explicit asynchronous acceptance/partial semantics. Remedy/verification: Map domain outcomes to correct API contract.
- **NJ32 Duplicate queue consumers:** Signal: Old and new worker both subscribed to same topic/cron. Legitimate exception: Documented sharding with idempotency. Remedy/verification: Retire superseded subscription and test exactly-once effects.
- **NJ33 Unnecessary dependencies:** Signal: Package installed for trivial existing capability or no longer imported. Legitimate exception: Security/compatibility requirement. Remedy/verification: Remove unused dependency from manifest and lock via package manager.
- **NJ34 Tests mock all external behavior:** Signal: Only unit stubs, no real route/queue/DB contract tests. Legitimate exception: Pure utilities with no side effects. Remedy/verification: Add representative integration and failure-injection tests.
- **NJ35 Runtime/version mismatch:** Signal: Uses Node APIs unsupported by declared engines/CI/prod runtime. Legitimate exception: Build transformation supplies support. Remedy/verification: Test against supported Node versions and module format.
- **NJ36 Unowned request cancellation:** Signal: Client disconnect or abort leaves expensive background work running. Legitimate exception: Durable job intentionally outlives connection. Remedy/verification: Propagate AbortSignal or detach with explicit ownership.


## Cross-file change and removal checklist

- Runtime route registration, middleware order, job subscriptions, process startup and background tasks.
- CommonJS `require`, ESM `import`, dynamic resolution, package `exports`, Node runtime version and deployment scripts.
- Shutdown, event loop blocking, streaming, cancellation, listener/timer ownership and DB/queue semantics.
- Public API backward compatibility and external consumers.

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

- [ ] All applicable 36 rules considered, without manufacturing findings.
- [ ] No AUDIT-mode edits.
- [ ] When writing code: old owner searched first, no shadow implementation created.
- [ ] For replacement: every known consumer migrated; superseded code file removed when safe; exceptions explicitly justified.
- [ ] `git diff --name-status` and old-symbol/route search inspected.
- [ ] Relevant compile/type/lint/build/tests (including failure behavior) run or accurately marked unavailable.
- [ ] Existing user changes, applied migrations, security and recovery safeguards preserved.
