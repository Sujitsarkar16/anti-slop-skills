# Anti-Slop Agent Skills

Four Agent Skills for reviewing and refactoring **Rust, Node.js, TypeScript, and Python**. Find duplicate implementations, trace the callers that still depend on them, and verify that a refactor leaves one working implementation.

[Browse the collection on Skills.sh](https://skills.sh/sujitsarkar16/anti-slop-skills)

## Try one in your project

Run this from the root of the project you want to review. This example installs the TypeScript skill for Codex.

```sh
npx skills add Sujitsarkar16/anti-slop-skills --skill typescript-anti-slop --agent codex --copy --yes
```

Then give your agent this prompt. In Codex, you can also select the skill from `/skills` or mention `$typescript-anti-slop`.

> Use the typescript-anti-slop skill to audit my API client. Trace callers, flag duplicate implementations and unhandled promises, and report findings with file and line references. Keep the audit read-only.

## Choose a skill

| Skill | Checks | Where to start |
| --- | ---: | --- |
| [`rust-anti-slop`](.agents/skills/rust-anti-slop/SKILL.md) | 34 | Tokio tasks, cancellation, error handling, crate boundaries |
| [`nodejs-anti-slop`](.agents/skills/nodejs-anti-slop/SKILL.md) | 36 | Duplicate routes, streams, queue workers, shutdown |
| [`typescript-anti-slop`](.agents/skills/typescript-anti-slop/SKILL.md) | 36 | Unsafe casts, runtime validation, duplicate API clients |
| [`python-anti-slop`](.agents/skills/python-anti-slop/SKILL.md) | 25 | Async tasks, exception handling, database and queue boundaries |

Each skill starts in **read-only audit** mode when you ask for a review. For an implementation or refactor, it checks for an existing owner, updates it in place where possible, and migrates and verifies callers before removing superseded code. The Node.js and TypeScript checks overlap. Report a shared defect once.

## Install for your agent

The current Skills CLI requires Node.js 22.20 or newer and Git. On Windows, use `npx.cmd` if PowerShell blocks the `npx` script. The `--copy` flag works without symlink privileges. [Skills CLI documentation](https://skills.sh/docs)

| Agent | `--agent` value | Manual project folder |
| --- | --- | --- |
| Codex | `codex` | `.agents/skills/` |
| Claude Code | `claude-code` | `.claude/skills/` |
| GitHub Copilot in VS Code | `github-copilot` | `.github/skills/` |
| Cursor | `cursor` | `.cursor/skills/` |
| Gemini CLI | `gemini-cli` | `.gemini/skills/` |
| OpenCode | `opencode` | `.opencode/skills/` |

Preview the skills available from the repository.

```sh
npx skills add Sujitsarkar16/anti-slop-skills --list
```

Install all four for your agent. Replace `claude-code` with the value from the table. Add `--global` to install for your user account across projects.

```sh
npx skills add Sujitsarkar16/anti-slop-skills --skill "*" --agent claude-code --copy --yes
```

### Install manually without Node.js

1. Download and extract [anti-slop-skills.zip](https://github.com/Sujitsarkar16/anti-slop-skills/releases/latest/download/anti-slop-skills.zip), or clone this repository and open `.agents/skills/`.
2. For each skill you want, copy the entire skill folder into the manual project folder above. Keep its `SKILL.md`, `references/`, and `LICENSE` together. For example, Codex should see `.agents/skills/typescript-anti-slop/SKILL.md` in your project.
3. Start a new agent session from the project if the skill does not appear. You can ask for the skill by name in your prompt.

For another compatible agent, use its documented skills directory. [Agent Skills format](https://agentskills.io/specification)

## Refactor example

> Use the python-anti-slop skill to refactor the queue worker. Preserve idempotency, trace how the worker is registered, and update the existing implementation if it can serve the change. If a replacement is needed, migrate the callers before removing the obsolete worker. Run the relevant tests and report what you verified.

## Optional replacement checker

`tools/replacement_guard.py` checks a JSON ledger for superseded files, missing replacements, and stale literal references. It is read-only. Check dynamic imports, runtime registrations, and external consumers separately.

From a clone of this repository, copy the example ledger and edit it for your project. Run the checker with Python 3.9 or newer (`python3` on systems that use that command). [Example ledger](examples/replacement-ledger.json)

```sh
python tools/replacement_guard.py --repo "path/to/your/project" --ledger "path/to/your/ledger.json"
```

## Feedback

If you try a skill, share the agent, prompt, and a small example of a finding it caught or missed. [Open an issue](https://github.com/Sujitsarkar16/anti-slop-skills/issues/new)

Released under the [MIT License](LICENSE).
