# AI GitHub Analytics

《基于 Python 的全球人工智能开源项目生态分析与技术发展趋势可视化平台》

本项目是四人合作的 Python 课程期末作业。项目计划从公开 GitHub 网页采集 AI 开源仓库信息，分析技术方向、热度与活跃度，并用可视化展示两期数据。当前演示使用已保存的主题页和仓库首页样本，已实现清洗、语言统计、Star 排名、概览页及排名回放。

## 在 Windows 上配置环境

在 VS Code 中打开本目录。Windows 上已安装 Python 3.11 和 Python Launcher 的成员可以在 PowerShell 终端运行以下命令。

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import requests, bs4, pandas; print(requests.__version__, bs4.__version__, pandas.__version__)"
```

如果 `py` 不可用，可以用 Python 3.11 解释器的完整路径执行 `-m venv .venv`。已有本地虚拟环境时，直接运行最后两条命令即可核对依赖。也可以在 VS Code 的「Python: Select Interpreter」中选择 `.venv\Scripts\python.exe`。

`pip check` 预期输出 `No broken requirements found.`，导入检查预期输出三个依赖的版本号。Beautiful Soup 的安装名为 `beautifulsoup4`，导入名为 `bs4`。

## 目录与分工

| 目录 | 计划用途 |
| --- | --- |
| `spider/` | B 负责网页结构验证、采集、解析与去重 |
| `analysis/` | C 负责数据清洗、统计和聚类 |
| `dashboard/` | D 负责图表、页面模板和静态资源 |
| `backend/` | A 负责 FastAPI、WebSocket 与系统整合 |
| `data/raw/` | 保存原始采集数据和来源记录 |
| `data/processed/` | 保存清洗后的数据和两期匹配结果 |
| `data/database/` | 预留本地数据库目录 |
| `reports/` | 保存分析报告和采集规则核查记录 |
| `logs/` | 保存本地运行日志 |
| `tests/` | 保存项目测试 |

Git 通过各目录的 `.gitkeep` 文件保留空目录。成员使用各自的 Git 身份提交代码，原始数据和日志在本地留存。

## 网页采集约束

正式采集前，核实 GitHub 的 robots.txt、可接受使用政策和服务条款，并确认具体 URL、字段与请求频率符合规则。课程采集使用 requests 请求公开网页、Beautiful Soup 解析 HTML、Pandas 整理数据。遇到访问控制或规则存在疑义时暂停相应采集。

首轮政策查阅和单页 HTML 检查见 [GitHub 网页数据源核查](reports/github-source-review.md)。

## 抓取主题首页试采

在安装 `requirements.txt` 后，可从项目根目录运行以下命令。程序检查当前 `robots.txt`，按顺序请求最多 8 个无查询参数的主题首页，每次至少间隔 3 秒。每轮写入带 UTC 时间的独立目录。

```powershell
.\.venv\Scripts\python.exe -m spider.crawl_topics
```

输出位于 `data/raw/topic_pilot/`。每个成功解析的主题保留原始 HTML；`topic_memberships.csv` 保留仓库与主题的对应关系，`repositories.csv` 按仓库 URL 去重，`manifest.json` 记录访问结果、采集时间和记录数。首页未提供的详情字段留空。试采采用各主题默认排序，适合验证抓取和字段覆盖，并用于估计下一阶段的样本量。

请求前会显示当前页面的 URL。Windows 上如果 Requests 未找到适用的环境代理，爬虫会沿用系统已配置的 HTTPS 代理，并检查 GitHub 是否在代理排除列表中。

要验证详情字段，可以把某一批的 `topic_memberships.csv` 传给详情试采命令。以下路径对应本机 2026 年 12 月 1 日的主题试采。

```powershell
.\.venv\Scripts\python.exe -m spider.crawl_details .\data\raw\topic_pilot\20261201T083949091340Z\topic_memberships.csv
```

程序从每个主题挑选第一个未被其他主题选中的仓库，最多访问 8 个仓库首页。结果与原始网页保存在 `data/raw/detail_pilot/`。详情表里的 `detail_snapshot_time` 记录详情页实际获取时间，主题页的采集时间保留在原始主题表中。

## 用已保存的网页验证字段

`spider/parse_sample.py` 读取本地主题页和一个对应的仓库首页，导出离线验证 CSV。在本机当前目录结构下，从项目根目录运行。

```powershell
.\.venv\Scripts\python.exe .\spider\parse_sample.py .\data\raw\offline_html\ai-topic-inspection.html .\data\raw\offline_html\ai-repo-inspection.html
```

预期在 `data/raw/offline_sample.csv` 产生 20 条样本。来源由 `source_topic_url` 和 `repo_url` 记录。详情字段仅从已保存的仓库首页补充。Issue 口径和仓库级许可证未核实，原始下载步骤也未记录精确采集时间，这三列保留为空。此文件用于核对字段，项目的正式采集轮次另行记录。

## 本地演示

从团队仓库 clone 后，可直接使用 [共享试采数据](data/shared/README.md) 重建大屏。正式批次另建目录，保留每一批的来源和时间。

在项目根目录运行以下命令。第一条用本机已保存的主题试采批次重建大屏，第二条启动本地服务。可以把 `--pilot` 后的路径换成另一批包含 `repositories.csv` 和 `topic_memberships.csv` 的目录。

```powershell
.\.venv\Scripts\python.exe .\run_demo.py --pilot .\data\raw\topic_pilot\20261201T083949091340Z --details .\data\processed\baseline_details_20261201.csv
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

交付包包含已生成的示例数据和本地 ECharts 资源。依赖已安装时也可以双击 `start_demo.cmd`。保持终端运行，在浏览器打开 `http://127.0.0.1:8000/`。业务演示使用本地文件和服务，重新抓取 GitHub 网页时才需要访问 GitHub。

- 项目概览使用 117 个去重仓库做排名和语言分布，使用 160 条主题归属展示技术方向覆盖及重叠。
- 技术趋势支持按主题、主要语言和更新时间筛选。创建年份及 Star–Fork 散点使用有对应字段的详情样本，另展示词云、箱线图、时间轴和聚类。
- 监控中心按排名顺序回放同批次的 5 条记录，服务端计算最近 5 秒 TPS 和最近 5 条的 Star 平均。偏离提示比较不同仓库的回放数值。Fork 未观测到时为缺失。

也可以向 `run_demo.py` 传入两个本地 HTML 路径，重建早期的单主题离线演示。

```powershell
.\.venv\Scripts\python.exe .\run_demo.py .\data\raw\offline_html\ai-topic-inspection.html .\data\raw\offline_html\ai-repo-inspection.html
```

## 两期对比

`data/processed/baseline_details_20261201.csv` 保存了 2026 年 12 月 1 日 8 个仓库首页的 Star、Fork 和同页观测时间。以后用同一份主题归属表再次运行详情爬虫时，会按同样的顺序选择这 8 个仓库。得到实际的后续期文件后运行：

```powershell
.\.venv\Scripts\python.exe -m analysis.snapshot_compare .\data\processed\baseline_details_20261201.csv <后续批次的repository_details.csv路径>
```

默认输出 `data/processed/snapshot_comparison.csv`，趋势页会显示匹配结果。比较按仓库 URL，后续期时间须晚于基线。只有两期都有值时才计算差值。当前交付保留真实试采基线，尚无第二期观测。
