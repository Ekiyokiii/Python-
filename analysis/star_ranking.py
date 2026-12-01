import argparse

import pandas as pd

parser = argparse.ArgumentParser(description="生成仓库 Star 排名")
parser.add_argument("source", nargs="?", default="data/processed/offline_sample_clean.csv")
sample = pd.read_csv(parser.parse_args().source, encoding="utf-8-sig", dtype={"stars": "Int64"})

# 按 Star 数降序取前五名，保留仓库链接以便回查。
top5 = sample.dropna(subset=["stars"]).nlargest(5, "stars")
ranking = top5[["repo_name", "language", "stars", "repo_url"]].copy()
ranking.insert(0, "rank", range(1, len(ranking) + 1))

output = "data/processed/star_top5.csv"
ranking.to_csv(output, index=False, encoding="utf-8-sig")
print(f"已保存 {len(ranking)} 条排名记录到 {output}")
