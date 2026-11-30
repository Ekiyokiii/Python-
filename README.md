# AI GitHub Analytics

《基于 Python 的全球人工智能开源项目生态分析与技术发展趋势可视化平台》

本项目是四人合作的 Python 课程期末作业。项目计划从公开 GitHub 网页采集 AI 开源仓库信息，分析技术方向、热度与活跃度，并用可视化展示两期数据。当前目录用于第一阶段项目初始化。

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
