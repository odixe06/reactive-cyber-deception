# Kaggle accounts for this project

## Inspect without switching

Run from the repo root in the `rcd` environment.

```bash
python scripts/kaggle/kaggle_account.py list
python scripts/kaggle/kaggle_account.py quota
python scripts/kaggle/kaggle_account.py health
python scripts/kaggle/kaggle_account.py plan --gpu-hours 8 --session-hours 4
```

Set hours from the actual plan and runtime per kernel. Compare available hours
and active sessions with the planned work. The [credential guide](kaggle-credentials.md)
covers saved OAuth snapshots and token-only accounts.

## Run commands as the kernel owner

```bash
python scripts/kaggle/kaggle_as.py "$owner" -- kaggle kernels status "$owner/$slug"
```

Use the owner from the [project ledger](../../../../docs/operation/kaggle-runs.md).
Each command receives its account through its process environment. For parallel
pulls, assign each owner and version a distinct destination.
[Pull commands and checks](pull-outputs.md#how).

For an explicit account save or switch, check the local helper's `--help` and
follow the [credential guide](kaggle-credentials.md). Keep credentials in the
local account store and out of command output.
