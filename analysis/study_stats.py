"""根据仓库样本与可选详情表计算趋势图所需的统计量。"""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def write_study(source, memberships, details, output):
    repos = pd.read_csv(source, encoding="utf-8-sig")
    repos["repo_key"] = repos["repo_url"].str.casefold()
    source_topics = pd.read_csv(memberships, encoding="utf-8-sig")
    if "topic_slug" not in source_topics:
        source_topics["topic_slug"] = source_topics["source_topic_url"].str.rsplit("/", n=1).str[-1]
    grouped_topics = source_topics.dropna(subset=["repo_url", "topic_slug"]).groupby(
        source_topics["repo_url"].str.casefold()
    )["topic_slug"].agg(lambda labels: "|".join(sorted(set(labels))))
    repos["sample_topics"] = repos["repo_key"].map(grouped_topics)
    if details:
        detail = pd.read_csv(details, encoding="utf-8-sig")
        detail["repo_key"] = detail["repo_url"].str.casefold()
        for field in ("forks", "created_at", "license", "detail_snapshot_time"):
            if field in detail:
                added = repos["repo_key"].map(detail.set_index("repo_key")[field])
                repos[field] = added.combine_first(repos[field]) if field in repos else added
        if "stars" in detail:
            repos["detail_stars"] = repos["repo_key"].map(detail.set_index("repo_key")["stars"])

    update = pd.to_datetime(repos["updated_at"], utc=True, errors="coerce", format="ISO8601")
    captured = pd.to_datetime(repos["snapshot_time"], utc=True, errors="coerce", format="ISO8601")
    created = pd.to_datetime(repos["created_at"], utc=True, errors="coerce", format="ISO8601")
    detail_time = pd.to_datetime(
        repos.get("detail_snapshot_time", repos["snapshot_time"]), utc=True,
        errors="coerce", format="ISO8601",
    )
    repos["created_year"] = created.dt.year.astype("Int64")
    repos["age_days"] = (captured.fillna(detail_time) - created).dt.days
    repos["days_since_update"] = (captured - update).dt.total_seconds().div(86400)
    repos.loc[repos["days_since_update"].lt(0), "days_since_update"] = np.nan
    repos["stars_per_fork"] = repos["stars"].div(repos["forks"].where(repos["forks"].gt(0)))
    tagged = Counter(tag for tags in repos["topics"].dropna() for tag in set(tags.split("|")) if tag)
    repos["pair_stars"] = repos.get("detail_stars", repos["stars"])
    pairs = repos.dropna(subset=["pair_stars", "forks"])
    correlation = pairs["pair_stars"].corr(pairs["forks"]) if len(pairs) >= 3 else None

    features = repos[["stars", "days_since_update"]].dropna()
    cluster_count = 0
    if len(features.drop_duplicates()) >= 3:
        log = np.log1p(features)
        scaled = StandardScaler().fit_transform(log)
        labels = KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(scaled)
        repos.loc[features.index, "cluster"] = pd.Series(labels + 1, index=features.index)
        cluster_count = len(features)
    else:
        repos["cluster"] = np.nan

    measurable = repos["days_since_update"].dropna()
    summary = {
        "repositories": len(repos),
        "star_count": int(repos["stars"].count()),
        "mean_stars": round(float(repos["stars"].mean()), 2) if repos["stars"].notna().any() else None,
        "activity_known": len(measurable),
        "active_30_days": int(measurable.le(30).sum()),
        "fork_stars_pairs": len(pairs),
        "pearson_r": round(float(correlation), 4) if correlation is not None and pd.notna(correlation) else None,
        "created_count": int(created.count()),
        "license_counts": {key: int(value) for key, value in repos["license"].value_counts().items()},
        "clustered_count": cluster_count,
        "tag_counts": sorted(tagged.items(), key=lambda item: (-item[1], item[0])),
    }
    output.mkdir(parents=True, exist_ok=True)
    repos.drop(columns="repo_key").to_csv(output / "study_repositories.csv", index=False, encoding="utf-8-sig")
    (output / "study_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--memberships", type=Path, required=True)
    parser.add_argument("--details", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    params = parser.parse_args()
    write_study(params.source, params.memberships, params.details, params.output)
