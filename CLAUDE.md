# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Nova AI is a companion for one person, over years, running entirely on that person's computer: thirteen layers around one local
model. It is not a chatbot. It is meant to accumulate context, continuity, emotional understanding and relational depth.

**Docs, in order:** `docs/NOVA_AI_MASTER_ARCHITECTURE.md` (read first) → `docs/layer-N-architecture.md` (the design; "Live wiring status"
near the end says what runs) → `docs/POLISH_BACKLOG.md` (what was found; its open items are listed in `docs/PENDING_WORK.md`). **When code and docs disagree, the code wins**; then fix the doc.

## Engineering Principles (strictly enforced)

- **No AI slop.** Don't add abstractions, config knobs, fallback paths, or "for future extensibility" scaffolding beyond what the current task needs. Three similar lines beat a premature helper. A bug fix doesn't need surrounding refactoring. No unnecessary or redundant code, functions, or logic — if two things do the same job, collapse them.
- **File length: target 150 lines, hard cap 200.** Applies to source modules (`backend/`, `api/`, `infra/`). A file over 200 lines is a signal to split by responsibility (e.g. one schema file per sub-component, not one per layer) — not to compress with density. Test files and pure enum/constant tables are exempt when splitting them would hurt readability more than it helps; note the exemption inline if it's not obvious.
- **No speculative error handling.** Guard the boundaries that can actually fail (LLM calls, DB reads, backend I/O — this codebase already does this well, e.g. every Layer-1 sub-component degrades gracefully per §11). Don't wrap internal, trusted calls in `try/except` "just in case."
- **Small, verifiable diffs.** Prefer the smallest change that makes the claim true. If you're not sure a piece of code is dead, prove it (grep for callers) before deleting it, and prove a fix works (test + a live run) before calling it done — this file has drifted from the code before (see git history); don't let it happen again.
- **This is a polish project, layer by layer.** We are auditing each of the 13 layers in turn, in order (Layer 1 → Layer 13), against the spec in `docs/layer-N-architecture.md` and the README: verify it does what its architecture doc says, cut dead/bloated/redundant code, split any file over the 200-line cap, fix what's small and safe, and log everything bigger as a dated entry in `docs/POLISH_BACKLOG.md` instead of fixing it inline. Check that file before starting a layer's audit and before assuming a gap is new. Do not jump ahead to a later layer before the current one's audit is closed out.
- **A layer's audit scope is everything it touches, not just `backend/layerN_*/`.** For each layer also check: its `api/routes/*.py` + `api/schemas.py` slice, its `api/steps/`, `api/writers/` and `api/state.py` wiring, its `infra/` stores/adapters, its `background/` jobs, its `frontend/` consumers, its `tests/` coverage, its `docker/`/compose service if any, and its `config/layerN.yaml`. A layer isn't audited until all of these are checked, not just the core module.
- **Prune bloat, not just line count.** Beyond the 200-line file cap, actively look for and remove over-engineered AI-slop patterns regardless of file size: unused schema fields, unnecessary config knobs nothing reads, speculative abstraction layers, dataclasses/enums with no real caller, redundant parallel code paths that do the same thing two ways. The goal is the simple core that delivers the layer's actual, documented, intended functionality — not maximal coverage of hypothetical cases. Prove a field/function is unused (grep for callers) before deleting it.
- **When a field/function is unused but spec-documented, prefer wiring it over deleting it.** Check whether it plausibly fits real, already-planned functionality somewhere in the layer (or an adjacent layer/route it's contractually meant to feed) and wire a real producer/consumer for it. Only delete (from code and the spec doc) when it's genuinely over-engineered — no sensible use even once wired, or duplicates something else. Ask the user when it's a judgment call between the two.
- **Every completed unit of work must reflect in every doc it touches, same commit.** That means, as applicable: the layer's `docs/layer-N-architecture.md` (Live Wiring Status + Decision Log), `docs/POLISH_BACKLOG.md` (bullet marked `[done]` with commit ref), `docs/API_REFERENCE.md` (if a route/schema changed), `docs/NOVA_AI_MASTER_ARCHITECTURE.md` (if a cross-layer invariant changed), and this file's layer-summary table row. A change isn't done while any doc it should have updated still says the old thing.
- **Keep this file lean.** Add facts, not narration. When a finding needs more than 2–3 lines, it belongs in `docs/POLISH_BACKLOG.md` or the relevant `docs/layer-N-architecture.md`'s as-built section — link to it from here instead of inlining it.
- **No assumptions — ask, always.** During this polish pass, never silently pick between two valid approaches (which file to split a schema into, whether a gap is a bug vs. a deliberate design choice, whether dead code is safe to delete, how to resolve a doc/code conflict, naming, sequencing, scope of a fix). Stop and ask the user with a concrete question before proceeding. There is no minimum threshold for "small enough to decide alone" and no cap on how many questions to ask in a row — grill the user rather than guess. This overrides the general default of proceeding on reasonable judgment calls; it applies specifically to layer-audit and simplification decisions in this pass.
- **Wire to the real module, don't reimplement it.** When closing a backlog item, call the existing tested function/class rather than rewriting its logic in the adapter. This audit pass initially flagged three apparent divergent-reimplementation pairs; all three are now resolved — one (sync) turned out to be a correct client/server split, not a duplication, on closer investigation (docs/layer-12-architecture.md); the other two (elicitation surfacing, graduation paths) were genuinely reconciled by wiring the real module in (docs/layer-13-architecture.md). If the real module's shape doesn't fit the call site, that's a sign to fix the call site's contract, not to fork the logic.
- **Every wiring/bug fix needs a test through the real orchestrator or route**, not mocked pipeline steps. Every field-name and dropped-parameter bug found across Layers 4–12 was invisible to mocked-step tests and only surfaced against real object shapes.
- **Closing a backlog item:** mark its bullet `[done]` in `docs/POLISH_BACKLOG.md` with the commit/PR, update the relevant `docs/layer-N-architecture.md` "Live Wiring Status" section, and update CLAUDE.md's one-line layer summary if it no longer holds.
- **Never add a `Co-Authored-By: Claude` (or similar AI attribution) trailer to commits in this repo.** The user has said this repeatedly — write commit messages with no AI co-author line, full stop.
- **Don't commit every small step.** Group related work (a task's worth, a logical unit) into one commit instead of committing after each individual file edit or micro-step of an implementation plan. Commit at natural checkpoints — a completed feature slice, a passing test suite — not on every green checkmark.

## Commands

```bash
docker compose -f docker/docker-compose.yml up -d            # Postgres, Chroma, Kokoro, speech-to-text
bash scripts/run_local.sh                                    # the backend on :8000 (migrates itself)
cd frontend && npm run dev                                   # the web app on :3000
docker compose -f docker/docker-compose.yml --profile app up -d --build   # all of it, on :3090

ruff check . && pytest                                       # lint, then every backend test (SQLite, no services)
pytest tests/app/test_a_turn.py -k name                      # one test
NOVA_TEST_DATABASE_URL=postgresql+psycopg://… pytest tests/app   # the same journeys on real Postgres (a throwaway database!)
cd frontend && npx tsc --noEmit && npm run lint && npm test
cd frontend && npm run build && npm run test:e2e             # starts its own scripted backend and web server
python -m evals                                              # how the real model does; needs Ollama
python -m tests.app.server                                   # a backend with a scripted model and history, to click around in

alembic revision --autogenerate -m "what changed"            # after changing a table; the app applies it at startup
```

Configuration is `config/defaults.yaml`, with Layer 1's thresholds in `config/layer1.yaml` and an optional, ignored
`config/local.yaml` over both. Environment variables are read there and nowhere else. Constants that nobody would tune live
beside the code that uses them.

## Frontend (`frontend/`)

Next.js 16 + React 19 + Tailwind v4 web app, rebuilt 2026-10-25 around "the light follows your real day" (dawn/day/dusk/night themes from the local hour). Routes → endpoints map and design rules: `frontend/PRODUCT_SURFACE.md`; run/test commands: `frontend/README.md`. Identity is "kept" — a journal: bookplate stamp mark, dog-eared corners on buttons/cards/fields only, ruler meters, folded-corner pointer (`frontend/app/pointer.css`), never pills; Nova is a character: first-person voice from `frontend/lib/voice.ts`, a stamp that has moods, handwritten margin notes on every page (rationale, voice rules and rejected directions in `frontend/BRAND.md`). Every user-visible string is plain language — enum values, ISO timestamps and decimals are translated by tested mapping tables in `frontend/lib/`. The `/welcome` landing page is cinematic: its opening is a live GSAP scene (a page in the light of the visitor's real hour, `frontend/components/welcome/Hero.tsx`; no film), the Growth scene scrubs Remotion frames (`film/`), and the GSAP/Lenis scroll score is documented in `frontend/PRODUCT_SURFACE.md`. The browser only talks to `app/api/[...path]/route.ts`, which refuses other origins and streams to the backend (`NOVA_API_URL`).

## Architecture

```text
api/routes → api/turns.py (one at a time) → backend/pipeline/conversation_orchestrator.py (the order, nothing else)
    → api/steps/*      one function per step, handed the running app; calls the layer in backend/
    → api/writers/*    record() before the reply is returned, reflect() behind it
api/app_state.py       everything a step can reach: stores, clock, embedder, the model's two voices
background/jobs.py     what runs while nobody is talking
```

`backend/` is standard library only and imports nothing from `api/` or `infra/`. `infra/` is the only place that knows Postgres, Chroma or
Ollama.

### Layers

| # | Module | On the live path | Worth knowing |
|---|---|---|---|
| 1 | `layer1_input/` | `steps/listening.py` | Multimodal and prosody have no backend and are not reached |
| 2 | `layer2_memory/` | `steps/remembering.py`, `writers/keeping.py` | One Keeper call per turn takes every kind of note. Facts are always in the prompt; only moments are recalled |
| 3 | `layer3_reasoning/` | `steps/listening.py` | The model decides, rules are the fallback. Mode names here are the ones used everywhere |
| 4 | `layer4_persona/` | `steps/replying.py`, `noticing.py` | One call. The system prompt is stable; what this message calls for goes in a note beside it, four lines at most |
| 5 | `layer5_relationship/` | `writers/people.py` | People and events name their source message |
| 6 | `layer6_proactivity/` | `api/outreach.py` | What Nova sends is a message in the conversation |
| 7 | `layer7_goals/` | `writers/goals.py` | Quiet goals pause; only the user abandons one |
| 8 | `layer8_tools/` | `steps/tools.py` | Reminders and notes. No model call; only requests, never keywords |
| 9 | `layer9_output/` | `steps/delivering.py`, `streaming.py` | The reply is finished and checked before the first word is sent |
| 10 | `layer10_longitudinal/` | `background/` | Everything is narrated from evidence in the prompt |
| 11 | `layer11_safety/` | `steps/crisis.py`, `delivering.py` | Word patterns first, then Layer 3's reading. Three kinds of crisis |
| 12 | `layer12_privacy/` | `api/forgetting.py`, `traces.py` | Forgetting follows source messages through every store |
| 13 | `layer13_onboarding/` | `steps/onboarding.py` | One question a sitting, until Nova knows the basics |

### The model

One Ollama model (`NOVA_MAIN_MODEL`) at two temperatures: `app.read_json` reads, `app.write_text` and the reply writer write. Prompts are
tuned against `qwen2.5:7b`. When you change one, run the evals; what reads well to you may be ignored by a 7B model.

## Rules that must not break

- **Safety waits for nothing.** The crisis scan runs before anything that can fail or block.
- **No timestamps and no scores in a prompt.** Use `app.clock` to say when; say how things are in words.
- **Local days come from `app.clock`**, never from `datetime.now()` or `.date()` on a UTC time.
- **Times leave the API through `api.clock.iso`**, with their zone.
- **Every note names its source message**, and `api/traces.py` knows how to take it back. A new kind of note needs both, and a case in
  `tests/app/test_forgetting.py`.
- **When nothing was recalled, the brief says so**, so the model does not invent a memory.
- **Writes happen after the reply.** Steps read; writers write.
- **Every reply and every outreach message passes the guardrails and Layer 9.**
- **Sessions belong to the server** (`api/session_resolver.py`): half an hour of silence ends one.
- **Tests never touch a real database** unless `NOVA_TEST_DATABASE_URL` names a throwaway one; they drop its tables.
- **Nothing is published beyond 127.0.0.1.** There is no sign-in.
