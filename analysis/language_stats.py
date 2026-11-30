import pandas as pd

sample = pd.read_csv("data/processed/offline_sample_clean.csv", encoding="utf-8-sig")

counts = sample["language"].fillna("未标注").value_counts()
summary = counts.rename_axis("language").reset_index(name="count")
summary["percentage"] = (summary["count"] / len(sample) * 100).round(2)

print(summary.to_string(index=False))
summary.to_csv(
    "data/processed/language_stats.csv",
    index=False,
    encoding="utf-8-sig",
)