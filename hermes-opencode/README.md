# Hermes · OpenCode

A web app that pairs a lightweight **Hermes-style orchestration layer** (task
planning, delegation, persistent memory) with the **[OpenCode](https://opencode.ai)
CLI** as the coding worker — powered entirely by your **OpenAI Codex (ChatGPT
Plus/Pro) subscription**. No per-token API key required.

```
React/Tailwind UI ──HTTP/SSE──▶ FastAPI ──▶ Hermes orchestrator
                                              ├─ planner   ─┐
                                              ├─ delegator ─┼─▶ OpenCode CLI ──▶ Codex subscription (OAuth)
                                              └─ memory (SQLite)
```

You give it a coding goal and a target git repo. Hermes asks OpenCode to break the
goal into steps, delegates each step back to OpenCode to actually edit the code,
streams the live output and diffs to the UI, and remembers what it learned about
the project for next time.

Because the only model is reached *through* OpenCode, both planning and coding run
on your Codex subscription — there are no other model credentials anywhere in the
system.

## Why "Hermes"?

It mirrors [Nous Research's Hermes Agent](https://nousresearch.com), whose bundled
OpenCode skill delegates coding tasks to OpenCode. This project reimplements that
orchestration pattern (plan → delegate → remember) as a small, self-contained
service you can run and inspect.

## Quick start

### 1. Prerequisites
- Python 3.10+
- Node 20+
- OpenCode CLI: `npm i -g opencode-ai`

### 2. Authenticate your Codex subscription (for real mode)
```bash
make auth          # installs the codex-auth plugin and runs `opencode auth login`
# choose the ChatGPT / Codex option (OAuth — no API key)
make auth-status   # verify
```

### 3. Install
```bash
cp .env.example .env
make install
```

### 4. Run
```bash
make backend   # FastAPI on http://127.0.0.1:8000
make frontend  # Vite UI on http://localhost:5173
```

Open http://localhost:5173, drop a git repo into the `workspaces/` directory
(the allowlisted root), enter its name + a goal, and watch it work.

## Mock mode (no subscription needed)

With `OPENCODE_MODE=mock` (or simply no `opencode` binary installed in `auto`
mode), a deterministic scripted client stands in for OpenCode. The entire UI,
orchestration loop, streaming, persistence and tests run offline — this is the
default for development and CI.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | liveness |
| `GET` | `/auth/status` | OpenCode availability / auth / effective mode |
| `POST` | `/goals` | create a goal `{goal, target_dir, options}` |
| `GET` | `/goals` | list goals (history) |
| `GET` | `/goals/{id}` | goal detail: plan + steps + diffs |
| `POST` | `/goals/{id}/run` | start an orchestration run → `run_id` |
| `GET` | `/runs/{run_id}/stream` | **SSE** live event stream |
| `POST` | `/runs/{run_id}/stop` | cancel an in-flight run |
| `GET` | `/memory` | browse cross-session project memory |

## Configuration

See `.env.example`. Key settings:

- `OPENCODE_MODE` — `auto` (real if `opencode` is installed, else mock) / `real` / `mock`
- `OPENCODE_MODEL` — model id passed to OpenCode (default `codex/gpt-5.2-codex`)
- `WORKSPACE_ROOT` — allowlisted base dir; every target repo must live inside it
- `REQUIRE_GIT_REPO` — require targets to be git repos so edits are recoverable
- `STEP_TIMEOUT_SEC`, `PLANNER_MAX_STEPS`, `MAX_CONCURRENT_RUNS`

## Safety

This runs an autonomous coding agent that edits files and runs tools. Guardrails:

- **Workspace allowlist** — targets must resolve inside `WORKSPACE_ROOT`; path
  escapes (`..`, symlinks) are rejected.
- **Git required** — targets must be git repos so every change is recoverable via
  `git diff` / `git checkout`. Per-step diffs are captured for the UI.
- **Localhost by default** — the backend binds to `127.0.0.1`. Do **not** expose it
  publicly without adding authentication; the blast radius is your filesystem.
- **Concurrency caps** and per-step timeouts bound runaway work.

## Tests

```bash
make test   # pytest, runs entirely in mock mode
make lint   # ruff
```

## Layout

```
backend/app/
  opencode/      OpenCode client: ABC + real CLI wrapper + mock + event parser
  orchestrator/  planner, delegator, plan→delegate→remember loop, prompts
  workspace/     target-dir allowlist + git snapshot/diff
  storage/       SQLModel models, db, repos (goals, plans, steps, events, memory)
  streaming/     run registry + SSE plumbing
  api/           auth, goals, run, memory routes
frontend/src/    React + Tailwind UI (new goal / run / history)
```
