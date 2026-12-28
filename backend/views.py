"""本地服务和单文件大屏共用一份读取逻辑，只输出页面需要的字段。"""
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ("star_top5", "language_distribution", "topic_coverage", "topic_overlap",
          "creation_trend", "stars_forks", "star_boxplot", "topic_words", "clusters",
          "activity_timeline")
BEIJING = timezone(timedelta(hours=8))


def rows(root, name):
    with (root / "data/processed" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def local_date(stamp):
    if not stamp:
        return ""
    return datetime.fromisoformat(stamp).astimezone(BEIJING).date().isoformat()


def study(root=ROOT):
    data = json.loads((root / "data/processed/study_summary.json").read_text(encoding="utf-8"))
    # 标签完整列表仍在 JSON 文件中。界面只展示词云使用的前 45 项。
    data["tag_counts"] = data["tag_counts"][:45]
    return data


def repositories(root=ROOT):
    fields = ("repo_name", "language", "repo_url", "stars", "updated_at", "sample_topics")
    data = []
    for source in rows(root, "study_repositories.csv"):
        row = {k: source.get(k, "") for k in fields}
        row["updated_date"] = local_date(row["updated_at"])
        if source.get("pair_stars") and source.get("forks"):
            row["pair_stars"] = int(float(source["pair_stars"]))
            row["pair_forks"] = int(float(source["forks"]))
        data.append(row)
    return data


def comparison(root=ROOT):
    path = root / "data/processed/snapshot_comparison.csv"
    records = rows(root, path.name) if path.is_file() else []
    if not records:
        return {"available": False}
    matched = [r for r in records if r["match_status"] == "both"]
    comparable = [r for r in matched if r["stars_delta"] != ""]
    gains = sorted((r for r in comparable if int(r["stars_delta"]) > 0),
                   key=lambda r: -int(r["stars_delta"]))
    dates = []
    for k in ("snapshot_time_t1", "snapshot_time_t2"):
        days = sorted({local_date(r[k]) for r in records if r[k]})
        dates.append([days[0], days[-1]] if days else [])
    return {
        "available": True,
        "dates": dates,
        "matched": len(matched),
        "baseline_only": sum(r["match_status"] == "left_only" for r in records),
        "followup_only": sum(r["match_status"] == "right_only" for r in records),
        "stars_comparable": len(comparable),
        "forks_comparable": sum(r["forks_delta"] != "" for r in matched),
        "total_change": sum(int(r["stars_delta"]) for r in comparable) if comparable else None,
        "top_star_gains": [
            {"repository": r["repo_key"].removeprefix("https://github.com/"),
             "baseline": int(r["stars_t1"]), "followup": int(r["stars_t2"]),
             "change": int(r["stars_delta"])}
            for r in gains[:5]
        ],
    }


def charts(root=ROOT):
    folder = root / "dashboard/generated"
    return {name: json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
            for name in CHARTS}


def replay_rows(mode="ranking", root=ROOT):
    """首页按累计 Star 排名，监控页按原采集顺序。两种都只用主题页 Star。"""
    if mode == "ranking":
        data = rows(root, "star_top5.csv")
    elif mode == "sample":
        data = [x for x in rows(root, "study_repositories.csv") if x["stars"] != ""][:60]
    else:
        raise ValueError("未知回放模式")
    return [{"rank": i, "repo_url": r["repo_url"], "repo_name": r["repo_name"],
             "stars": int(r["stars"])} for i, r in enumerate(data, 1)]
