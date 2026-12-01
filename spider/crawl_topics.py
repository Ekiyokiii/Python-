"""低频采集八个 GitHub 主题的公开首页，保存网页原件和试采表。"""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from urllib import request as urllib_request

from bs4 import BeautifulSoup
import pandas as pd
from protego import Protego
import requests

from .parse_sample import COLUMNS, GITHUB, parse_topic


USER_AGENT = "AIGitHubAnalyticsCoursePilot/1.0"
TOPICS = (
    "llm",
    "machine-learning",
    "deep-learning",
    "computer-vision",
    "natural-language-processing",
    "generative-ai",
    "ai-agents",
    "speech-recognition",
)


def use_windows_proxy(session):
    """沿用 Windows 已配置的 HTTPS 代理，并尊重代理排除规则。"""
    if sys.platform != "win32":
        return
    environment = requests.utils.get_environ_proxies(GITHUB)
    if requests.utils.select_proxy(GITHUB, environment):
        return
    if urllib_request.proxy_bypass("github.com") or urllib_request.proxy_bypass_registry("github.com"):
        return
    proxy = urllib_request.getproxies_registry().get("https")
    if proxy:
        session.proxies["https"] = proxy
        print("使用 Windows 已配置的 HTTPS 代理。", flush=True)


def fetch(session, url, content_type):
    print(f"请求 {url}", flush=True)
    response = session.get(url, timeout=(8, 20), allow_redirects=False)
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code}，停止本轮试采：{url}")
    if not response.headers.get("Content-Type", "").lower().startswith(content_type):
        raise ValueError(f"响应格式不符，停止本轮试采：{url}")
    return response


def load_access_rules(session, output):
    robots = fetch(session, f"{GITHUB}/robots.txt", "text/plain")
    (output / "robots.txt").write_bytes(robots.content)
    if not any(line.lower().startswith("user-agent:") for line in robots.text.splitlines()):
        raise ValueError("robots.txt 未找到适用的规则格式，停止试采。")
    rules = Protego.parse(robots.text)
    delay = max(3.0, rules.crawl_delay(USER_AGENT) or 0)
    rate = rules.request_rate(USER_AGENT)
    if rate and rate.requests > 0:
        delay = max(delay, rate.seconds / rate.requests)
    return rules, delay


def main():
    started = datetime.now(timezone.utc)
    output = Path("data/raw/topic_pilot") / started.strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True)
    memberships = []
    pages = []
    failure = None

    with requests.Session() as session:
        session.headers["User-Agent"] = USER_AGENT
        try:
            use_windows_proxy(session)
            rules, delay = load_access_rules(session, output)

            for topic in TOPICS:
                url = f"{GITHUB}/topics/{topic}"
                if not rules.can_fetch(url, USER_AGENT):
                    print(f"跳过 {topic}：robots.txt 禁止访问", flush=True)
                    pages.append({"topic_slug": topic, "url": url, "status": "disallowed"})
                    continue

                # 请求串行执行，收到错误或重定向时停止本轮。
                time.sleep(delay)
                response = fetch(session, url, "text/html")
                collected = datetime.now(timezone.utc).isoformat(timespec="seconds")
                html_file = f"{topic}.html"
                (output / html_file).write_bytes(response.content)
                page = BeautifulSoup(response.content, "html.parser")
                rows = list(parse_topic(page).values())
                if any(row["source_topic_url"].rstrip("/") != url for row in rows):
                    raise ValueError(f"主题页的 canonical 地址与请求不一致：{url}")

                memberships.extend({
                    **row, "snapshot_time": collected, "topic_slug": topic,
                } for row in rows)
                pages.append({
                    "topic_slug": topic,
                    "url": url,
                    "status": "collected",
                    "snapshot_time": collected,
                    "html_file": html_file,
                    "rows": len(rows),
                })
                print(f"{topic}: {len(rows)} 条", flush=True)
        except (requests.RequestException, ValueError) as error:
            failure = str(error)
            print(f"试采中止：{failure}", flush=True)

    # 保留主题归属，同时另存一份可用于仓库级统计的去重表。
    source = pd.DataFrame(memberships, columns=[*COLUMNS, "topic_slug"])
    for field in ("stars", "forks", "open_issues"):
        source[field] = source[field].astype("Int64")
    unique = source.loc[~source["repo_url"].str.casefold().duplicated()]

    if not source.empty:
        source.to_csv(output / "topic_memberships.csv", index=False, encoding="utf-8-sig")
        unique.to_csv(output / "repositories.csv", index=False, encoding="utf-8-sig")

    manifest = {
        "status": "complete" if failure is None and not source.empty else "incomplete",
        "user_agent": USER_AGENT,
        "started_at": started.isoformat(timespec="seconds"),
        "pages": pages,
        "membership_count": len(source),
        "unique_repo_count": len(unique),
        "error": failure,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"主题归属 {len(source)} 条，去重仓库 {len(unique)} 个。输出目录：{output}")
    return 0 if manifest["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
