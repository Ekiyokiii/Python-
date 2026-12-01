"""每个主题选一个仓库，试采公开仓库首页的 Fork 数、创建时间与许可证。"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import pandas as pd
import requests

from .crawl_topics import TOPICS, USER_AGENT, fetch, load_access_rules, use_windows_proxy
from .parse_sample import GITHUB, REPO_PATH, enrich_repo


def select_samples(memberships):
    samples = []
    seen = set()
    for topic in TOPICS:
        group = memberships.loc[memberships["topic_slug"].eq(topic)]
        for url in group["repo_url"]:
            path = urlsplit(url).path
            if (
                url != f"{GITHUB}{path}"
                or not REPO_PATH.fullmatch(path)
                or any(part in {".", ".."} for part in path.split("/"))
            ):
                raise ValueError(f"仓库地址格式无效：{url}")
            if url.casefold() not in seen:
                seen.add(url.casefold())
                samples.append({"repo_url": url, "topic_slug": topic})
                break
    if not samples:
        raise ValueError("主题归属表中没有待核对的仓库。")
    return samples


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("memberships", type=Path, help="首页试采生成的 topic_memberships.csv")
    args = cli.parse_args()
    try:
        memberships = pd.read_csv(
            args.memberships, usecols=["repo_url", "topic_slug"],
            dtype="string", keep_default_na=False, encoding="utf-8-sig",
        )
        samples = select_samples(memberships)
    except (OSError, ValueError) as error:
        cli.error(str(error))

    started = datetime.now(timezone.utc)
    output = Path("data/raw/detail_pilot") / started.strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True)
    records = []
    pages = []
    failure = None

    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        try:
            use_windows_proxy(session)
            rules, delay = load_access_rules(session, output)
            for sample in samples:
                url = sample["repo_url"]
                if not rules.can_fetch(url, USER_AGENT):
                    pages.append({**sample, "status": "disallowed"})
                    print(f"跳过 {url}：robots.txt 禁止访问", flush=True)
                    continue

                time.sleep(delay)
                response = fetch(session, url, "text/html")
                collected = datetime.now(timezone.utc).isoformat(timespec="seconds")
                html_file = f"{sample['topic_slug']}.html"
                (output / html_file).write_bytes(response.content)
                record = {
                    **sample, "forks": None, "created_at": None,
                    "detail_snapshot_time": collected, "html_file": html_file,
                }
                page = BeautifulSoup(response.content, "html.parser")
                enrich_repo({url.casefold(): record}, page)
                record.setdefault("license", None)
                record.setdefault("license_status", "not_found")
                record["stars"] = record.pop("detail_stars", None)
                record["snapshot_time"] = collected
                records.append(record)
                pages.append({**sample, "status": "collected", "html_file": html_file})
                print(
                    f"Fork={record['forks']}，创建时间={record['created_at']}，"
                    f"许可证={record['license'] or record['license_status']}", flush=True,
                )
        except (requests.RequestException, ValueError) as error:
            failure = str(error)
            print(f"详情试采中止：{failure}", flush=True)

    if records:
        table = pd.DataFrame(records)
        for field in ("stars", "forks"):
            table[field] = table[field].astype("Int64")
        table.to_csv(output / "repository_details.csv", index=False, encoding="utf-8-sig")
    manifest = {
        "status": "complete" if failure is None and len(records) == len(samples) else "incomplete",
        "source_memberships": str(args.memberships),
        "started_at": started.isoformat(timespec="seconds"),
        "user_agent": USER_AGENT,
        "selected": samples,
        "pages": pages,
        "error": failure,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"采集 {len(records)}/{len(samples)} 个仓库详情。输出目录：{output}")
    return 0 if manifest["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
