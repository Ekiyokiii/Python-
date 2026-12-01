import argparse

import pandas as pd

parser = argparse.ArgumentParser(description="统计仓库主要语言")
parser.add_argument("source", nargs="?", default="data/processed/offline_sample_clean.csv")
sample = pd.read_csv(parser.parse_args().source, encoding="utf-8-sig")

counts = sample["language"].fillna("未标注").value_counts()
summary = counts.rename_axis("language").reset_index(name="count")
summary["percentage"] = (summary["count"] / len(sample) * 100).round(2)

print(summary.to_string(index=False))
summary.to_csv(
    "data/processed/language_stats.csv",
    index=False,
    encoding="utf-8-sig",
)
