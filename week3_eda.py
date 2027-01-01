"""第 3 周：按任务书要求完成数据清洗与探索性分析（EDA）。

处理内容：
1. 去重与缺失值处理（含处理理由）
2. 异常值/离群点识别（不盲目删除，保留并标记）
3. 特征工程：正则提取、时间标准化、分类变量分箱
4. 多维度 groupby 聚合、文本高频词提取
5. 输出清洗表、统计表与 EDA 摘要，并确定大屏 6 个核心维度
"""
from collections import Counter
from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "eda_tables"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- 1. 读取与去重
raw = pd.read_csv(ROOT / "repositories.csv", encoding="utf-8-sig")
raw_count = len(raw)
data = raw.copy()

data["repo_url"] = data["repo_url"].astype("string").str.strip()
data["language"] = data["language"].astype("string").str.strip().replace("", pd.NA)
data = data.dropna(subset=["repo_url"])
data = data.loc[data["repo_url"].ne("")]
before_dedup = len(data)
data = data.loc[~data["repo_url"].str.casefold().duplicated()].copy()
dedup_removed = before_dedup - len(data)

# ---------------------------------------------------------------- 2. 缺失值处理
# 四个字段全列缺失（2000/2000），无法用均值/中位数/众数填充，也不做虚构，直接从分析表移除
ALL_NULL_COLS = [c for c in data.columns if data[c].isna().all()]
data = data.drop(columns=ALL_NULL_COLS)
# language 缺失 182 条：单列为「未标注」，不删除记录，保留 stars 等有效信息
data["language"] = data["language"].fillna("未标注")
# description 缺失 4 条：填空字符串，不影响文本分析
data["description"] = data["description"].fillna("")

# ---------------------------------------------------------------- 3. 异常值识别
# stars 严重右偏，用 IQR 标记离群点；星标是真实热度差异，不删除，只加标记列
q1, q3 = data["stars"].quantile([0.25, 0.75])
iqr = q3 - q1
upper = q3 + 1.5 * iqr
data["is_star_outlier"] = data["stars"] > upper
outlier_count = int(data["is_star_outlier"].sum())
outlier_max = int(data["stars"].max())

# ---------------------------------------------------------------- 4. 特征工程
# 正则提取 owner 与 repo（从 repo_url）
extracted = data["repo_url"].str.extract(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo_name_url>[^/?#]+)", expand=True
)
data["owner"] = extracted["owner"]
# 时间标准化：统一解析为 UTC
for col in ("updated_at", "snapshot_time"):
    data[col + "_dt"] = pd.to_datetime(data[col], format="ISO8601", errors="coerce", utc=True)
# 更新滞后天数 = 采集时刻 - 最后更新时间
data["staleness_days"] = (
    data["snapshot_time_dt"] - data["updated_at_dt"]
).dt.total_seconds() / 86400
data["recent_30d"] = data["staleness_days"].between(0, 30)
# 分类变量分箱：Star 层级
data["star_bin"] = pd.cut(
    data["stars"],
    bins=[-1, 999, 4999, 9999, 49999, 10**9],
    labels=["<1k", "1k-5k", "5k-10k", "10k-50k", "50k+"],
)
# topics 拆分为标签列表（管道符分隔）
data["topic_list"] = data["topics"].fillna("").str.split("|")

# 保存清洗后数据（不含中间 list 列）
export_cols = [c for c in data.columns if c not in ("topic_list", "updated_at_dt", "snapshot_time_dt")]
data[export_cols].to_csv(ROOT / "week3_clean_data.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- 5. 多维度 EDA
lang = (
    data.groupby("language", as_index=False)
    .agg(仓库数=("repo_name", "size"), Star中位数=("stars", "median"), Star均值=("stars", "mean"))
    .sort_values("仓库数", ascending=False)
)
lang["占比（%）"] = (100 * lang["仓库数"] / len(data)).round(2)
lang.to_csv(OUT / "01_language_stats.csv", index=False, encoding="utf-8-sig")

star_bin = (
    data.groupby("star_bin", observed=False, as_index=False)
    .agg(仓库数=("repo_name", "size"), Star中位数=("stars", "median"))
)
star_bin["占比（%）"] = (100 * star_bin["仓库数"] / len(data)).round(2)
star_bin.to_csv(OUT / "02_star_bin_stats.csv", index=False, encoding="utf-8-sig")

# 主题标签频次（拆分后计数）
topic_counter = Counter(t.strip() for lst in data["topic_list"] for t in lst if t.strip())
topic_df = pd.DataFrame(topic_counter.most_common(30), columns=["topic标签", "出现次数"])
topic_df["覆盖率（%）"] = (100 * topic_df["出现次数"] / len(data)).round(2)
topic_df.to_csv(OUT / "03_topic_freq.csv", index=False, encoding="utf-8-sig")

# 更新时间趋势（按月）
data["update_month"] = data["updated_at_dt"].dt.to_period("M").astype(str)
monthly = (
    data.groupby("update_month", as_index=False)
    .agg(仓库数=("repo_name", "size"), Star中位数=("stars", "median"))
)
monthly.to_csv(OUT / "04_monthly_trend.csv", index=False, encoding="utf-8-sig")

# 语言 × 是否近期更新的交叉聚合
lang_recent = (
    data.groupby(["language", "recent_30d"], as_index=False)
    .agg(仓库数=("repo_name", "size"))
    .pivot(index="language", columns="recent_30d", values="仓库数")
    .fillna(0)
    .astype(int)
    .reset_index()
)
lang_recent.columns = ["language", "非近30天更新", "近30天更新"]
lang_recent.to_csv(OUT / "05_language_recent.csv", index=False, encoding="utf-8-sig")

# 文本高频词：description 为英文，用正则做英文分词 + 停用词过滤
STOP = set(
    "the a an and or of to for in on with by from is are be as at this that it its your you "
    "can using use into via more all new open source tool tools data model models ai build "
    "built based make makes made will not but if so we our their they them has have had".split()
)
words = Counter()
for text in data["description"]:
    for w in re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{2,}", text.lower()):
        if w not in STOP:
            words[w] += 1
word_df = pd.DataFrame(words.most_common(30), columns=["关键词", "出现次数"])
word_df.to_csv(OUT / "06_description_keywords.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- 6. 输出摘要
summary = []
summary.append("# 第 3 周清洗与 EDA 统计摘要\n")
summary.append(f"原始数据 {raw_count} 条 × {raw.shape[1]} 字段；按 `repo_url` 去重移除 {dedup_removed} 条，清洗后 {len(data)} 条。\n")
summary.append("## 缺失值处理及理由\n")
summary.append(f"- 整列缺失并移除：{', '.join(ALL_NULL_COLS)}（均为 {raw_count}/{raw_count} 缺失，无法用均值/中位数/众数填充，不做虚构，不参与后续分析）。")
summary.append("- `language` 缺失 182 条（9.1%）：填入「未标注」，保留记录参与 Star 及活跃度统计。")
summary.append("- `description` 缺失 4 条：填空字符串，不影响文本词频分析。")
summary.append("- 清洗后保留 11 个可用字段，并新增 owner、star_bin、staleness_days、recent_30d、update_month 等派生字段。\n")
summary.append("## 异常值识别\n")
summary.append(f"- `stars` 呈严重右偏（均值 {data['stars'].mean():,.2f}，中位数 {data['stars'].median():,.0f}，最大 {outlier_max:,}）。")
summary.append(f"- 按 IQR 规则（上界 {upper:,.1f}）识别出 {outlier_count} 个离群点。这些是真实的高星项目，不删除，用 `is_star_outlier` 列标记，统计描述以中位数为主。\n")
summary.append("## 核心统计结果\n")
summary.append(f"- 语言分布：{lang.iloc[0]['language']} {lang.iloc[0]['仓库数']} 个（{lang.iloc[0]['占比（%）']}%），前 3 名合计 {lang.head(3)['占比（%）'].sum():.2f}%。")
summary.append(f"- Star 分箱：{star_bin.loc[star_bin['仓库数'].idxmax(), 'star_bin']} 区间最多（{star_bin['仓库数'].max()} 个）。")
summary.append(f"- 近 30 天更新：{int(data['recent_30d'].sum())} 个（{100*data['recent_30d'].mean():.1f}%）。")
summary.append(f"- 高频主题标签：{', '.join(topic_df.head(5)['topic标签'].tolist())}。")
summary.append(f"- 描述高频关键词：{', '.join(word_df.head(8)['关键词'].tolist())}。")
summary.append("\n## 建议大屏展示的 6 个核心维度\n")
summary.append("1. **语言分布**（饼图/柱状图）：Python 占比近半，体现 AI 项目生态特征")
summary.append("2. **Star 排名 Top N**（横向柱状图）：头部项目对比，配 KPI 中位数/均值")
summary.append("3. **Star 分层分布**（柱状图/箱线图）：展示右偏分布与离群点")
summary.append("4. **主题标签覆盖**（词云/柱状图）：`topics` 拆分后的高频标签")
summary.append("5. **更新时间趋势**（折线图）：按月统计活跃度，配近 30 天更新占比")
summary.append("6. **语言 × 近期活跃度交叉对比**（分组柱状图/热力图）：多维下钻\n")
summary.append("> 说明：本批数据 `description` 为英文，文本高频词采用英文正则分词 + 停用词过滤（与任务书 jieba 中文分词目标一致，但对英文更适合）；本机虚拟环境未安装 jieba。\n")
summary.append("## 输出文件\n")
summary.append("- `week3_clean_data.csv`：清洗并特征工程后的分析表")
summary.append("- `eda_tables/01~06_*.csv`：6 张统计明细表")
summary.append("- `week3_eda.py`：可复现脚本")

(ROOT / "week3_eda_summary.md").write_text("\n".join(summary), encoding="utf-8")
print("\n".join(summary))
print("\n[OK] 输出完成")
