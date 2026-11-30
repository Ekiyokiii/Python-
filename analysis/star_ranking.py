import pandas as pd

sample = pd.read_csv("data/processed/offline_sample_clean.csv", encoding="utf-8-sig")

# 按 Star 数降序取前五名，保留仓库链接以便回查。
top5 = sample.dropna(subset=["stars"]).nlargest(5, "stars")
ranking = top5[["repo_name", "language", "stars", "repo_url"]].copy()
ranking.insert(0, "rank", range(1, len(ranking) + 1))

output = "data/processed/star_top5.csv"
ranking.to_csv(output, index=False, encoding="utf-8-sig")
print(f"已保存 {len(ranking)} 条排名记录到 {output}")