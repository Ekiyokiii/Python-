from pathlib import Path

import pandas as pd

source = Path("data/raw/offline_sample.csv")
output = Path("data/processed/offline_sample_clean.csv")
data = pd.read_csv(source, encoding="utf-8-sig")
original_count = len(data)

# 去掉首尾空格，按仓库 URL 去重，保留第一次出现的记录。
data["repo_url"] = data["repo_url"].astype("string").str.strip()
data["language"] = data["language"].astype("string").str.strip().replace("", pd.NA)
data = data.dropna(subset=["repo_url"])
data = data.loc[data["repo_url"].ne("")].drop_duplicates(subset="repo_url").copy()

# 计数必须是非负整数。Int64 允许整数列保留空值。
for column in ("stars", "forks", "open_issues"):
    counts = pd.to_numeric(data[column], errors="coerce")
    valid = counts.ge(0) & counts.mod(1).eq(0)
    data[column] = counts.where(valid).astype("Int64")

# 将日期统一解析为 UTC，缺失或无法解析的日期留空。
for column in ("created_at", "updated_at", "snapshot_time"):
    data[column] = pd.to_datetime(
        data[column], format="ISO8601", errors="coerce", utc=True
    )

output.parent.mkdir(parents=True, exist_ok=True)
data.to_csv(output, index=False, encoding="utf-8-sig")
print(f"原始 {original_count} 条，清洗后 {len(data)} 条")
print(f"已保存至 {output}")