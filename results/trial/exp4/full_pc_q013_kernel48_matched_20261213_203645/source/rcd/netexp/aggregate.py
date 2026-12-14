"""Per-configuration aggregate of per-round results: mean / SD / min / max of every measure and the
share of rounds that meet each of the paper's criteria. The official report quotes the means."""
from __future__ import annotations

import pandas as pd


def aggregate(rounds: pd.DataFrame, keys: list[str], measures: list[str], criteria: list[str]) -> pd.DataFrame:
    rows = []
    for k, g in rounds.groupby(keys, sort=True):
        row = dict(zip(keys, k if isinstance(k, tuple) else (k,)), rounds=len(g))
        for m in measures:
            v = pd.to_numeric(g[m], errors="coerce")
            row.update({f"{m}_mean": v.mean(), f"{m}_sd": v.std(ddof=1), f"{m}_min": v.min(), f"{m}_max": v.max()})
        for c in criteria:
            row[f"pass_{c}"] = g[c].astype(float).mean()
        rows.append(row)
    return pd.DataFrame(rows)


def write(rounds: pd.DataFrame, root, keys: list[str], measures: list[str], criteria: list[str]) -> pd.DataFrame:
    """rounds.csv (every round, every measure and criterion) + aggregate.csv; prints the means."""
    rounds.to_csv(root / "rounds.csv", index=False)
    agg = aggregate(rounds, keys, measures, criteria)
    agg.to_csv(root / "aggregate.csv", index=False)
    cols = keys + ["rounds"] + [f"{m}_mean" for m in measures] + [f"pass_{c}" for c in criteria]
    print(agg[cols].round(3).to_string(index=False))
    return agg
