# GitHub AI 开源项目分析

Python 课程大作业。项目从 8 个 GitHub AI 主题采集公开仓库信息，用 Pandas 清洗，用 Pyecharts 和 FastAPI 展示图表，并通过 WebSocket 回放已保存的排名数据。第五周完成了三页联调、KPI 卡片、视觉映射和时间轴轮播，并交付演示录屏；之后又补充了直接请求 GitHub Search API 的在线模式。

## 第五周定稿

- [第五周联调与定稿](reports/第五周/第五周联调与定稿.md)
- [第五周演示录屏](reports/第五周/第五周演示录屏.mp4)
- [第五周录屏讲稿](reports/第五周/第五周录屏讲稿.md)
- [联调验收结果](reports/第五周/联调验收结果.json)

概览页顶部为 4 张 KPI 卡片：去重仓库 **2,000**、双期可比 **1,000**、Python 项目 **961（48.05%）**、Python + LLM **151**。趋势页的 Star–Fork 散点图增加视觉映射，时间轴改为自动轮播。

## 下载与运行

1. 下载[期末提交包 ZIP](reports/期末/Python大作业_最终提交包.zip)，完整解压，再进入解压后的 `AI_GitHub_Analytics` 文件夹。
2. 安装 Python 3.11。用 VS Code 打开解压出的项目文件夹，然后打开「终端 → 新建终端」。
3. 在 PowerShell 依次运行以下三行。首次安装依赖需要联网。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start_demo.cmd
```

4. 保持终端开着，用浏览器打开 [本地大屏](http://127.0.0.1:8000/)。演示结束后，在终端按 Ctrl+C 停止服务。图表随包提供，日常演示无需重新爬取。

GitHub 仓库页面不提交 `data/raw`、`data/processed` 和 `dashboard/generated`，直接 clone 后只能浏览源码。**完整演示请下载提交包**；提交包内包含两期原始网页及 CSV、详情样本、清洗数据、源码和生成好的图表。

## 页面怎么用

| 页面 | 可以演示的功能 |
|---|---|
| 概览 | 4 张 KPI 卡片、Star 排名、语言分布、主题覆盖与重叠，以及 WebSocket 排名回放 |
| 技术趋势 | 按技术方向、语言、更新日期筛选，两期对比，视觉映射，时间轴自动轮播 |
| 监控中心 | 点击「开始回放」，查看 WebSocket 接收条数、TPS 和 Star 滑动平均 |
| 在线模式 | 直接请求 GitHub Search API，查看当前主题的实时 Top 10、仓库总数和配额；默认每 20 秒刷新 |

正式展示批次包含 2,000 个不同仓库，两期共有 1,000 个仓库可以比较 Star；Python 项目 961 个，其中同时命中 llm 的 151 个。创建年份、许可证与 Star–Fork 散点使用 8 个详情样本。

## 在线模式（GitHub API）

在浏览器打开 `http://127.0.0.1:8000/live`。页面通过后端 WebSocket `/ws/live` 获取 GitHub Search API 当前快照，不读取固定批次，也不会改写 `data/` 里的数据。

- 默认查询 `topic:llm`，按 Star 降序取前 10，可通过页面下拉框切换 8 个技术方向。
- 默认每 20 秒刷新一次；未认证的 GitHub Search API 约有 10 次/分钟配额。
- 页面显示 `total_count`、Top 1、Top 10 表和 ECharts 柱状图；配额、抓取时间和连接状态都会显示。
- 需要网络。GitHub API 不可用时页面会显示具体错误，不会退回成一个看似在线的假数据；离线演示仍可从“监控中心”进入。
- 可选环境变量：`GITHUB_TOKEN` 用于提高限流配额，`GITHUB_LIVE_TOPIC` 设置默认主题，`GITHUB_LIVE_INTERVAL` 设置刷新秒数。PowerShell 示例：

```powershell
$env:GITHUB_TOKEN = "你的 GitHub Token"
.\start_demo.cmd
```

不要把 token 写进代码或提交到 Git。依赖中的 `truststore` 用于让请求使用 Windows 系统证书库；这比依赖某一台电脑的临时 CA 文件更适合课堂环境。

在线模式检查：

```powershell
.\.venv\Scripts\python.exe tests\check_live.py
```

该检查会访问 GitHub API，需要网络。

## 数据与材料

- `data/raw/week2_20261206`：首批 1,000 个仓库及原始网页。
- `data/raw/practice_2000`：后一期 2,000 个仓库及原始网页。
- `data/raw/detail_pilot/20261209T072449848052Z`：8 个仓库详情及原始网页。
- `data/processed`：清洗、分析与两期对比结果。
- `reports/第五周`：本周联调、录屏、讲稿和验收结果。
- `reports/期末`：报告、答辩 PPT、演示视频、AI 协作记录和 Git 记录。

## 重建结果

从项目根目录执行下面两条命令。首条清洗数据并生成图表，第二条计算两期差值。

```powershell
.\.venv\Scripts\python.exe run_demo.py --pilot data/raw/practice_2000 --details data/raw/detail_pilot/20261209T072449848052Z/repository_details.csv
.\.venv\Scripts\python.exe -m analysis.snapshot_compare data/raw/week2_20261206/repositories.csv data/raw/practice_2000/repositories.csv
```

答辩时可先看 KPI 卡片和语言分布，再进入趋势页筛选 Python 和 llm，查看两期对比与视觉映射，最后打开监控中心回放 5 条记录。

启动服务后，可在另一个终端执行下面的检查脚本，核对 KPI、两期对比、视觉映射、自动轮播和 WebSocket：

```powershell
.\.venv\Scripts\python.exe tests\check_week5.py
```

这个脚本不访问外网；在线模式的检查使用单独的 `tests\check_live.py`。

## 答辩和阶段材料

- [期末报告 PDF](reports/期末/AI_GitHub_Analytics_Final_Report.pdf)
- [答辩 PPT](reports/期末/AI_GitHub_Analytics_Final_Defense.pptx)
- [期末演示视频](reports/期末/AI_GitHub_Analytics_Final_Demo.mp4)
- [AI 协作记录](reports/期末/AI协作记录.md)和 [Git 记录](reports/期末/Git记录.txt)
- [第二周至第四周阶段材料](https://github.com/Ekiyokiii/Python-/tree/main/reports)
