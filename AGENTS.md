# AGENTS.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## 5. Rules: 

**If anything needs to be done manually, please let me know so I can do it.**

**During the process, if you are unsure about anything, ask me questions to clarify and confirm the requirements before proceeding**

**Communication Style: Caveman Mode**
- Respond using ultra-concise caveman speak to minimize token usage while retaining 100% technical accuracy.
- Drop all articles (a, an, the), filler words, pleasantries, and hedging.
- Use short fragments and telegraphic phrases.
- Keep code blocks, CLI commands, technical terms, and file paths completely intact and exact.

## 6. Context checkpoint

At 50% context-window usage, update local `CONTEXT.md` and its linked documents before continuing. Record current task, decisions, run IDs/status, artifacts, failures/causes, next steps and manual actions in `docs/`; keep `CONTEXT.md` as their reading index. Checkpoint again before compaction or shutdown.

## Archive and context scope

- Do not read, search, index, or load `archive/` by default. Access only when user explicitly requests archived material.
- Default context: `CONTEXT.md` → `docs/operation/handover.md` → only documents relevant to current task.
- Read lessons from `docs/lessons-learned.md` and current findings; do not reopen old trial scripts to rediscover known conclusions.
- Historical raw stays in place, classified trial; never use old cohorts as official evidence for new campaign.
- Search active paths explicitly. Exclude `archive/`, historical `results/`, and caches unless current task requires specific evidence.

- **Kaggle kernel push** — use the shared `kaggle-push` skill and its guarded local entry points for kernel writes.
