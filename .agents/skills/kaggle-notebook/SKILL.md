---
name: kaggle-notebook
description: Run GPU notebooks on Kaggle (2x T4) for this project — read quota, pick a saved account, push a kernel, watch its status, pull its output, stop a session. Use whenever work touches Kaggle kernels, Kaggle Models, GPU quota or saved Kaggle accounts ("chạy trên Kaggle", "kiểm quota", "kéo kết quả", "push kernel").
---

# Kaggle notebooks (2x T4)

## Shared kernel push limit

When planning a launch wave, diagnosing QUEUED, or saving a kernel version, read the shared `kaggle-push` skill installed on the host.
Use the guarded local CLI or SDK entry point for every kernel write. Pushes for each account share a
120-second cooldown across projects. Other accounts and read operations can proceed during the wait.

For a completed kernel that needs a continuation, start pulling and auditing as soon as its exact
version reaches `COMPLETE`. Push the continuation only after the checkpoint passes audit and at least
**15 minutes (900 seconds)** have elapsed since the predecessor completed. Use the Kaggle completion
time or, if unavailable, the first verified `COMPLETE` observation. Record it with the exact ref and
follow the shared rule for manual and automated pushes.

The helper scripts live in the repo-root `scripts/kaggle/` (local, shared with the
`kaggle-llm-hosting` skill); `scripts/kaggle_watch.py` polls kernels and pulls each when it finishes.
Paths below are repo-root. Python and the Kaggle CLI (2.2.5, OAuth via kagglesdk) come from the
project env: `PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python`, with `/home/odixe/Tools/miniconda3/envs/rcd/bin`
on `PATH` so child processes find `kaggle`.

## Local tooling

Kaggle CLI is pinned to **2.2.5** in `environment.yml`. For a historical output pull, pass
`<owner>/<slug>/<version>` to `pull_kernel_output.py`. The helper preserves the
version across every listing page. CLI 2.2.5
streams/resumes downloads; the helper still traverses all pages automatically and
checks missing files. Verify expected artifacts after either path.
`kernels push --no-run` saves a version without execution; it does not cancel a worker.

The checkout is `/home/odixe/project/reactive-cyber-deception`; use `rcd`. Local setup is documented in repository-root `docs/setup.md`.
Choose an account by live quota and available GPU session slots, not a fixed default. Use process-scoped credentials and leave the global login unchanged. Read `references/kaggle-credentials.md` before using token-only accounts; Quota/health/plan support token-only accounts; global OAuth switches still require snapshots. Environment setup does not authorize a new GPU launch.

## This project's kernels only (user, 2026-10-22)

The ledger `docs/operation/kaggle-runs.md` lists every kernel this project pushed: owner/slug, push
time, purpose, status, output. Add the row at push time, update it when you pull. Watch, pull, report
and stop only kernels in the ledger. Sessions of the user's other projects share these accounts; they
matter only as taken slots (a rejected push, a nonzero `gpu_reserved`) — leave them unreported.

## Every notebook stops itself (user, 2026-10-22)

The user is often away and no programmatic stop exists, so an idle or hung session would burn GPU
quota until Kaggle's 12 h cap. Every kernel this project pushes carries the `GUARD` cell
(`kaggle/probe_notebook.py`, right after `LOG`), with `BUDGET_S` / `STALL_S` in front of it:

- **Budget** = set-up + work at the measured rate × 1.3 (`budget_min` in `kaggle/gen_batch_notebook.py`;
  override `--budget-min`). Past it the guard kills every child process and ends the kernel; outputs
  already in `/kaggle/working` stay. Long loops call `draining(margin)` and take no new job when it
  would end after the deadline.
- **Stall**: once work calls `progress()`, `STALL_S` (20 min) without another call stops the kernel
  the same way; `progress(False)` disarms it across set-up stretches (model load, next server pair).
- Request/subprocess timeouts stay below the budget (`REQUEST_TIMEOUT_S` 900 s).
- A new kind of kernel is pushed only once it has these; size the budget from a measured rate, then
  record the rate next to `DOCS_PER_MIN` when the run finishes. `probe.log` shows `GUARD stop why=`.

## Account policy (user, 2026-10-21)

Rotating the saved accounts in `~/.kaggle/accounts/` is allowed. Run each account-scoped command
**process-scoped** — `$PY scripts/kaggle/kaggle_as.py <user> -- <command>` — so the global login stays
as it is. Name the account in the reply for every push, and record kernel → owner in the ledger.
Never print credential files or tokens; report account names only.

## Concurrency: 2 GPU sessions per account

Each account runs **at most 2 GPU batch sessions at once**; a third push is rejected with
`Maximum batch GPU session count of 2 reached.` Treat it as a hard capacity of 2 slots per account:

- Before a push, count the account's sessions that are still `RUNNING`/`QUEUED`
  (`kaggle kernels status <owner>/<slug>` for each kernel recorded under that owner).
- More than 2 kernels in parallel means spreading them over accounts, 2 per account, each kernel's
  `id` set to `<that-owner>/<slug>`.
- A finished session frees its slot; queue the next kernel on the slot that frees.
- The user's other projects run on the same accounts, so slots can be taken by kernels this project
  never pushed: a nonzero `gpu_reserved` in the quota read signals live sessions, and a push rejected
  with the message above means pick another account, not retry.

## Steps

1. **Quota.** `$PY scripts/kaggle/kaggle_account.py quota` (all saved accounts, no switch); for a batch,
   `plan --gpu-hours N --session-hours H`. Free hours = `max(0, allowed - used - reserved)`; quota
   refreshes weekly per account. Done when every planned kernel has an account with enough free
   hours *and* a free session slot.
2. **Notebook + metadata.** Build both from a generator script in the repo (e.g.
   `kaggle/probe_notebook.py`), never by hand. Every `kernel-metadata.json` carries
   `"is_private": true`, `"enable_gpu": true`, `"machine_shape": "NvidiaTeslaT4"` (exact string; any
   other value silently becomes one P100), a pinned `docker_image` digest, the full `id`
   `<owner>/<slug>`, and `model_sources` / `dataset_sources` as needed. The notebook document also
   carries `metadata.kaggle = {accelerator: nvidiaTeslaT4, isGpuEnabled: true, ...}`. Its first
   cell asserts exactly 2 devices with capability (7, 5). Details and the measured failures:
   [library-runtime.md](references/library-runtime.md), [kaggle-mcp.md](references/kaggle-mcp.md) §Push.
3. **Runtime.** Leave the image's torch alone; install an extra stack (vLLM, llama.cpp) into its own
   venv and run it in a subprocess. Kaggle Models mount under `/kaggle/input/` with a nesting that
   varies; locate them by a recursive search for `config.json`. A gated model (Llama, Gemma) mounts
   only after the account has accepted the license on the model page — a manual action for the
   user, per account.
4. **Push.** `$PY scripts/kaggle/kaggle_as.py <owner> -- kaggle kernels push -p <build-dir>`, then the ledger row. The push
   starts a GPU run, so it needs the user's go-ahead for that piece of work.
5. **Watch.** `$PY scripts/kaggle_watch.py <owner>/<slug> ...` in the background (polls every 120 s,
   pulls each finished kernel to `kaggle/out/<slug>/`). On `ERROR`, read the pulled log before
   changing code.
6. **Pull.** `$PY scripts/kaggle/kaggle_as.py <owner> -- $PY scripts/kaggle/pull_kernel_output.py <owner>/<slug>/<version> -p <dest>`;
   require exit 0 and verify expected artifact coverage. The kernel log lands in
   `<dest>/<slug>.log`. Recovery and gaps: [pull-outputs.md](references/pull-outputs.md).
   Done when the pull exits 0 and the expected output files parse.
7. **Stop.** No programmatic stop works, hence the guard above. A kernel without it (pushed before
   2026-10-22 03:10) that looks hung: give the user the kernel URL and the clicks
   ([stop-session.md](references/stop-session.md)), then verify via quota/status.

## Reference

- [multi-account.md](references/multi-account.md) covers quota, planning and process-scoped commands.
- [kaggle-credentials.md](references/kaggle-credentials.md) covers the local account store.
- Some initial helper code came from MobiHet on 2026-10-21. Active helpers are under
  `scripts/kaggle/` and covered by `$PY -m pytest -q scripts/kaggle`.
