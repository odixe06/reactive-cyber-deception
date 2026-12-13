# Pull project artifacts from Kaggle

Find the owner, slug, exact version and expected output in the [project ledger](../../../../docs/operation/kaggle-runs.md).
Collect the terminal log and available output even when a project run ends in error.

## How

Run from the repo root in the `rcd` environment. Set `owner`, `slug` and
`version` from the ledger. Use a distinct directory for each owner and version.

```bash
dest="kaggle/out/$owner/$slug/v$version"
python scripts/kaggle/kaggle_as.py "$owner" -- \
  python scripts/kaggle/pull_kernel_output.py "$owner/$slug/$version" -p "$dest"
```

The helper follows all listing pages, writes available kernel log to
`$dest/$slug.log` and resumes interrupted downloads from `.part` files.
After a failed pull, retry the same version into the same directory. Use
`--pattern` for a selective repair, then verify the complete expected inventory.
Exit 0 confirms the selected transfers finished. Compare artifact filenames and
document IDs with the run contract before importing them.

To preserve the executed notebook when needed, save it separately from the source.

```bash
python scripts/kaggle/kaggle_as.py "$owner" -- \
  python scripts/kaggle/download_executed_notebook.py "$owner/$slug" \
    --version "$version" --output "$dest/$slug.executed.ipynb"
```

## Exp3 audit

Validate generation JSONL, metrics and logs required by the specific run.
Check unique IDs and coverage against its protocol. For canonical publication,
record provenance and SHA-256 and use the [Exp3 runbook](../../../../docs/runbook.md#exp3--công-bố-canonical-từ-output-đã-audit).
Update the ledger with exact version, result, local path and missing artifacts.
