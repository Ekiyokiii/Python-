"""按仓库 URL 比较在不同时间采集的快照，并为缺失指标保留空值。"""

import argparse
from pathlib import Path

import pandas as pd

METRICS = ("stars", "forks", "open_issues", "updated_at")


def load_snapshot(path):
    table = pd.read_csv(path, encoding="utf-8-sig", dtype={"repo_url": "string"})
    table["repo_key"] = table["repo_url"].str.strip().str.rstrip("/").str.casefold()
    table["snapshot_time"] = pd.to_datetime(
        table["snapshot_time"], errors="coerce", utc=True, format="ISO8601",
    )
    if table.empty or table["repo_key"].fillna("").eq("").any():
        raise ValueError(f"{path} 缺少有效仓库 URL")
    if table["repo_key"].duplicated().any() or table["snapshot_time"].isna().any():
        raise ValueError(f"{path} 包含重复仓库或无效采集时间")
    for field in METRICS[:3]:
        if field not in table:
            table[field] = pd.Series(pd.NA, index=table.index, dtype="Int64")
        table[field] = pd.to_numeric(table[field], errors="coerce").astype("Int64")
    table["updated_at"] = pd.to_datetime(
        table.get("updated_at", pd.NaT), errors="coerce", utc=True, format="ISO8601",
    )
    return table[["repo_key", "repo_url", "snapshot_time", *METRICS]]


def compare(baseline, followup):
    if followup["snapshot_time"].min() <= baseline["snapshot_time"].max():
        raise ValueError("后一期的采集时间必须晚于基线批次")
    paired = baseline.merge(
        followup, on="repo_key", how="outer", suffixes=("_t1", "_t2"),
        indicator="match_status", validate="one_to_one",
    )
    for name in METRICS[:3]:
        paired[f"{name}_delta"] = paired[f"{name}_t2"] - paired[f"{name}_t1"]
    changed = paired["updated_at_t1"].ne(paired["updated_at_t2"])
    both = paired[["updated_at_t1", "updated_at_t2"]].notna().all(axis=1)
    paired["updated_at_changed"] = changed.astype("boolean").where(both)
    return paired


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("followup", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/processed/snapshot_comparison.csv"))
    args = parser.parse_args()
    try:
        result = compare(load_snapshot(args.baseline), load_snapshot(args.followup))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(result["match_status"].value_counts().to_string())


if __name__ == "__main__":
    main()
