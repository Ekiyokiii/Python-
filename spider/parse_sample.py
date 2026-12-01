"""从本地 GitHub 网页样本提取仓库字段并导出 CSV。"""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import pandas as pd


GITHUB = "https://github.com"
REPO_PATH = re.compile(r"/[\w.-]+/[\w.-]+", re.ASCII)
COLUMNS = [
    "repo_name", "description", "language", "stars", "forks", "open_issues",
    "created_at", "updated_at", "license", "topics", "repo_url",
    "snapshot_time", "source_topic_url",
]


def parse_topic(page):
    """主题页只提取仓库卡片中能直接识别的字段。"""
    canonical = page.select_one('link[rel="canonical"][href]')
    source_url = canonical["href"] if canonical else None
    if not source_url or not source_url.startswith(f"{GITHUB}/topics/"):
        raise ValueError("主题 HTML 缺少 GitHub Topics 的 canonical 地址。")

    rows = {}
    for card in page.select("article"):
        links = card.select("h3 a[href]")
        if not links or not REPO_PATH.fullmatch(links[-1]["href"]):
            continue

        repo_url = urljoin(GITHUB, links[-1]["href"])
        description = card.select_one("p")
        language = card.select_one('[itemprop="programmingLanguage"]')
        counter = card.select_one('[id="repo-stars-counter-star"][title]')
        star_text = counter["title"].replace(",", "") if counter else ""
        updated = card.select_one("relative-time[datetime]")
        rows.setdefault(repo_url.casefold(), {
            "repo_name": links[-1].get_text(strip=True),
            "description": description.get_text(" ", strip=True) if description else None,
            "language": language.get_text(strip=True) if language else None,
            "stars": int(star_text) if star_text.isascii() and star_text.isdecimal() else None,
            "updated_at": updated["datetime"] if updated else None,
            "topics": "|".join(tag.get_text(strip=True) for tag in card.select("a.topic-tag")),
            "repo_url": repo_url,
            "source_topic_url": source_url,
        })

    if not rows:
        raise ValueError("主题 HTML 中找不到支持的仓库卡片。")
    return rows


def enrich_repo(rows, page):
    """按仓库 URL 匹配详情页，只补充样本中已核实的字段。"""
    canonical = page.select_one('meta[property="og:url"][content]')
    repo_url = canonical["content"].rstrip("/").casefold() if canonical else ""
    if repo_url not in rows:
        raise ValueError("仓库详情页的 URL 与主题页中的仓库不匹配。")

    row = rows[repo_url]
    for script in page.select('script[data-target="react-app.embeddedData"]'):
        try:
            payload = json.loads(script.string or "{}").get("payload", {})
        except json.JSONDecodeError:
            continue

        repo = payload.get("codeViewLayoutRoute", {}).get("repo", {})
        sidebar = payload.get("sidebarAbout", {})
        if not isinstance(sidebar, dict):
            continue
        created_at = repo.get("createdAt")
        forks = sidebar.get("forksCount")
        stars = sidebar.get("stargazerCount")
        if isinstance(created_at, str) and created_at:
            row["created_at"] = created_at
        if type(forks) is int and forks >= 0:
            row["forks"] = forks
        if type(stars) is int and stars >= 0:
            row["detail_stars"] = stars
        # 只使用 GitHub 仓库元数据中的许可证标识。
        license_info = (sidebar.get("repo") or {}).get("license")
        spdx_id = license_info.get("spdxId") if isinstance(license_info, dict) else None
        if isinstance(spdx_id, str) and spdx_id.strip():
            if spdx_id.upper() in {"NOASSERTION", "NONE"}:
                row.setdefault("license_status", "unclassified")
            else:
                row["license"] = spdx_id
                row["license_status"] = "identified"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("topic_html", type=Path, help="主题页的本地 HTML 文件")
    cli.add_argument("repo_html", type=Path, help="其中一个仓库首页的本地 HTML 文件")
    cli.add_argument("--output", type=Path, default=Path("data/raw/offline_sample.csv"))
    args = cli.parse_args()

    try:
        rows = parse_topic(BeautifulSoup(args.topic_html.read_bytes(), "html.parser"))
        enrich_repo(rows, BeautifulSoup(args.repo_html.read_bytes(), "html.parser"))
    except (OSError, ValueError) as error:
        cli.error(str(error))

    table = pd.DataFrame(rows.values(), columns=COLUMNS)
    for field in ("stars", "forks", "open_issues"):
        table[field] = table[field].astype("Int64")

    # UTF-8 BOM 方便 Windows Excel 识别编码；缺失值在 CSV 中保留为空。
    args.output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"已导出 {len(table)} 条离线样本到 {args.output}")


if __name__ == "__main__":
    main()
