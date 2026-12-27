# AI 协作与排错记录

## 1. GitHub 网页首次试采超时

终端报告读取 github.com 超时，清单记录 0 个仓库。经过排查，爬虫增加了 Windows HTTPS 代理配置读取，并遵循代理排除规则。重新运行后，8 个主题首页取得 160 次仓库出现，按网址去重后剩 117 个。相关代码在 spider/crawl_topics.py，首批清单保存在原始批次中。

## 2. PowerShell 命令缺少批次目录参数

将 --pilot 与目录拆成两次执行时，Python 报 expected one argument，PowerShell 随后将目录当成命令。将完整命令放到同一行后，正式数据成功生成图表。通过 start_demo.cmd 运行生成好的网页时，只需在浏览器打开本地地址。

## 3. 打开 CSV 时找错路径

使用一个新终端后，$batch 没有赋值，Invoke-Item 实际查找 D:\repositories.csv。检查硬盘目录后确认 practice_2000 已有 2,000 行，改用明确的批次路径即可打开。旧批次仍可按各自目录访问。

## 4. 趋势图缺少详情字段

列表页的 Fork 和创建日期为空。先检查字段覆盖，再按 8 个主题各选一个不同仓库低频读取详情，取得 8 对同页 Star 与 Fork。图表标注样本数量，跨批次 Fork 差值继续留空。

## 5. 第五周 KPI 卡片的数据口径

联调时发现概览页只有一行指标文字，要做 4 张 KPI 卡片还缺 Python 项目数、Python 占比和 Python+LLM 交集。直接在前端写死数字会与筛选结果脱节。新增 `/api/kpis`，从 `study_repositories.csv` 按 `language` 和 `sample_topics` 聚合，双期可比数从 `snapshot_comparison.csv` 计算；浏览器验证结果为 2,000、1,000、961、151，与趋势页筛选 151 条的结果一致。

## 6. 在线模式接入：本地证书与限流

新增 GitHub 在线模式时，直接用 `requests` 请求 `api.github.com` 在当前 Windows 代理环境下报证书验证失败（unable to get local issuer certificate）。在线数据模块改用 `urllib3` 配合 `truststore` 读取系统证书库，同时保留 Windows 代理与排除规则；仍无法连接时，页面显示具体错误，不伪装成在线数据。未认证的 Search API 配额为每分钟 10 次，页面默认 20 秒刷新一次，并显示剩余配额；设置 `GITHUB_TOKEN` 可提高配额。浏览器验证：`/live` 能显示当前 `topic:llm` 的仓库总数和 Top 10，切换主题后榜单更新。

课程项目的采集、清洗与联调使用 Codex 辅助。各阶段结果以实际 CSV、采集清单、浏览器验证和 Git 记录为依据。
