---
name: project-docs
description: Where this project's knowledge lives and how to keep it current — CONTEXT.md is only an index, every fact lives in one doc under docs/. Use at session start (reading order), at session end or before a reboot (handover), and whenever recording a decision, finding, run status, Kaggle launch or manual action, or editing CONTEXT.md or docs/.
---

# Project docs: index + single source of truth

`CONTEXT.md` (repo root) is an **index**: it says what to read, in which order, and why. It holds no decisions, status, findings or commands. Each kind of fact has exactly one home below; write it there and link to it from elsewhere.

## Homes

| Fact | Home | Write style |
|---|---|---|
| Decision agreed with the user | `docs/decisions.md` | one row per topic, newest first, with date; a changed decision edits its row |
| Paper vs rebuild, item by item | `docs/fidelity-audit.md` | status ✅ ⚙️ 🔧 ➖ ❓ |
| Technical choice where the paper is silent, with reason | `docs/deviations.md` | numbered N*/H* |
| Verified finding (measured or tried) | `docs/findings.md` | phenomenon → cause / fix, grouped by area |
| Official results, progress per experiment | `docs/results.md` | means ± SD, pass rate, N |
| Where result data lives | `results/official/README.md` (official runs only, controls named next to the runs they pair with); `results/trial/README.md` (every wrong-technique or test batch: experiment, date, what was wrong) | one row per folder; a batch run with a wrong technique moves to `results/trial/<exp>/<batch>/` |
| How to rerun an experiment, tools used | `docs/runbook.md` | commands + tool table |
| Manual demo for video recording | `submission/demo/README.md` | per demo: commands, terminal panes, what to film |
| LLM hosting (API quota, Kaggle T4 recipes, benchmarks) | `docs/llm-hosting.md` | measured tables |
| **Latest operation** | `docs/operation/` | see below |

`docs/operation/` holds the state that changes every session:

- `handover.md` — **rewritten** at every session end: state when stopped, what runs where, ordered next steps each with a completion criterion, open issues, the user's manual actions.
- `kaggle-runs.md` — ledger, one row per kernel this project pushed (account/slug, push time, purpose, status, output). Add the row at push time.
- `restart.md` — commands to check and restart everything.
- `session-log.md` — one entry per session, newest first: what was done, key results. History, not state.

## Session start

Read `CONTEXT.md`, then `docs/operation/handover.md`, then the docs it points at for the step in hand. Check the running jobs it lists before starting new work.

## Session end, or before the user reboots

Done when every item holds:

1. `handover.md` describes the stop moment: every running or stopped job with how to check or resume it, the next steps in order, open issues, manual actions.
2. Every kernel pushed this session has its row in `kaggle-runs.md` with its last known status.
3. New decisions, findings and deviations sit in their homes, not only in `handover.md` or the chat.
4. `session-log.md` has this session's entry.
5. `CONTEXT.md` still lists every doc that exists, and nothing else.
6. Keep project state in these repo documents; update Codex memory only when the user explicitly asks.

## Writing rules

- One fact, one place: link instead of copying. When a fact moves, delete the old copy.
- Dates are absolute (2026-10-22), times local (UTC+7).
- Docs are in Vietnamese, short, for the user and the next agent; commands are copy-pasteable from the repo root.
- Owner override (2026-10-24 pre-wipe backup): version docs, agent instructions, skills, helpers and logs in the private repo. Back up large/ignored project data and runtime in its private GitHub Release; keep a restore index and SHA-256 verification. Exclude `.env` and real API/account credentials. Generated lab SSH/TLS keys, VM images and checkpoints are explicitly allowed in the private backup.
