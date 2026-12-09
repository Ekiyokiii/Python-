"""第二周正式采集：逐页保存，按仓库网址去重，达到目标后停止。"""
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

from .crawl_topics import GITHUB, TOPICS, USER_AGENT, fetch, load_access_rules, use_windows_proxy
from .parse_sample import COLUMNS, parse_topic


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--target", type=int, default=1000, help="目标去重仓库数，默认 1000")
    args = parser.parse_args()
    if args.target < 1:
        parser.error("--target 必须是正整数")
    out = args.batch
    out.mkdir(parents=True, exist_ok=True)
    records = []
    seen = set()
    pages = []
    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        use_windows_proxy(session)
        rules, delay = load_access_rules(session, out)
        for number in range(1, 31):
            for topic in TOPICS:
                base = f"{GITHUB}/topics/{topic}"
                url = base if number == 1 else f"{base}?page={number}"
                html = out / f"{topic}-{number}.html"
                meta = html.with_suffix(".json")
                if not meta.exists():
                    if not rules.can_fetch(url, USER_AGENT):
                        continue
                    time.sleep(delay)
                    response = fetch(session, url, "text/html")
                    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    html.write_bytes(response.content)
                    meta.write_text(json.dumps(dict(url=url, snapshot_time=stamp, html_file=html.name)), encoding="utf8")
                page = json.loads(meta.read_text(encoding="utf8"))
                rows = parse_topic(BeautifulSoup(html.read_bytes(), "html.parser")).values()
                for row in rows:
                    if row["source_topic_url"].split("?")[0].rstrip("/") != base:
                        raise ValueError(f"主题不匹配 {url}")
                    if not row["repo_name"] or row["stars"] is None:
                        continue
                    records.append(dict(row, topic_slug=topic, source_page=url, snapshot_time=page["snapshot_time"]))
                    seen.add(row["repo_url"].casefold())
                pages.append(page)
                print(f"{url}  unique={len(seen)}", flush=True)
                if len(seen) >= args.target:
                    break
            if len(seen) >= args.target:
                break
    df = pd.DataFrame(records, columns=[*COLUMNS, "topic_slug", "source_page"])
    repos = df.loc[~df.repo_url.str.casefold().duplicated()]
    df.to_csv(out / "topic_memberships.csv", index=False, encoding="utf-8-sig")
    repos.to_csv(out / "repositories.csv", index=False, encoding="utf-8-sig")
    (out / "manifest.json").write_text(json.dumps(dict(target=args.target,pages=pages,unique_repo_count=len(repos),
        membership_count=len(df),status="complete" if len(repos) >= args.target else "incomplete"),indent=2),encoding="utf8")
    return 0 if len(repos) >= args.target else 1


if __name__ == "__main__":
    raise SystemExit(main())
