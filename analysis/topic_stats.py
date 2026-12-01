"""统计主题覆盖和两两重叠。"""

import argparse
from pathlib import Path

import pandas as pd

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("memberships", type=Path)
source = pd.read_csv(parser.parse_args().memberships, encoding="utf-8-sig")
if "topic_slug" not in source:
    source["topic_slug"] = source["source_topic_url"].str.rsplit("/", n=1).str[-1]

pairs = source[["repo_url", "topic_slug"]].dropna().copy()
pairs["repo_url"] = pairs["repo_url"].str.strip().str.casefold()
pairs["topic_slug"] = pairs["topic_slug"].str.strip()
pairs = pairs.loc[pairs["repo_url"].ne("") & pairs["topic_slug"].ne("")].drop_duplicates()
if pairs.empty:
    parser.error("找不到有效的仓库与主题归属。")

topics = pairs["topic_slug"].drop_duplicates().tolist()
flags = pd.crosstab(pairs["repo_url"], pairs["topic_slug"]).reindex(columns=topics)
# 主题列的点积等于同时出现在这两个主题中的仓库数。
overlap = flags.T @ flags
shared = flags.loc[flags.sum(axis=1).gt(1)].sum()
summary = pd.DataFrame({
    "topic_slug": topics,
    "repo_count": flags.sum().to_numpy(),
    "shared_count": shared.to_numpy(),
})
summary["exclusive_count"] = summary["repo_count"] - summary["shared_count"]

output = Path("data/processed")
output.mkdir(parents=True, exist_ok=True)
summary.to_csv(output / "topic_counts.csv", index=False, encoding="utf-8-sig")
overlap.to_csv(output / "topic_overlap.csv", index_label="topic_slug", encoding="utf-8-sig")
print(f"{len(topics)} 个主题，{len(pairs)} 条主题归属，{flags.sum(axis=1).gt(1).sum()} 个仓库跨主题")
