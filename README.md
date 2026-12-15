# GitHub AI 开源项目分析

Python 课程大作业。项目从 8 个 GitHub AI 主题采集公开仓库信息，用 Pandas 清洗，用 Pyecharts 和 FastAPI 展示图表，并通过 WebSocket 回放已保存的排名数据。

## 第四周组会

- [四人讲稿](reports/第四周/第四周组会_四人讲稿.txt) · [运行说明](reports/第四周/第四周验收与运行.md) · [课堂大屏运行包](reports/第四周/第四周大屏运行包.zip)
- [直接查看课堂数据](https://kaiyuan-maibo.deed.page/full/#home?period=week2_20261206%3Apractice_2000&metric=stars)

课堂链接已选中 12 月 6 日至 7 日的记录，打开后应看到 **2,000 个仓库**。先选 Python，再选大模型（llm），匹配数会依次变为 **961** 和 **151**。线上页面与课堂版布局不同，按讲稿逐步演示时建议使用上面的运行包。

日常浏览可打开[轻量首页](https://kaiyuan-maibo.deed.page/)或[完整分析](https://kaiyuan-maibo.deed.page/full/)。在线榜会尝试更新数据，汇报时请用固定批次。

## 下载与运行

1. 下载[最终提交包 ZIP](reports/期末/Python大作业_最终提交包.zip)，完整解压，再进入解压后的 AI_GitHub_Analytics 文件夹。
2. 安装 Python 3.11。用 VS Code 打开解压出的项目文件夹，然后打开「终端 → 新建终端」。
3. 在 PowerShell 依次运行以下三行。首次安装依赖需要联网。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start_demo.cmd
```

4. 保持终端开着，用浏览器打开 [本地大屏](http://127.0.0.1:8000/)。演示结束后，在终端按 Ctrl+C 停止服务。图表随包提供，日常演示无需重新爬取。

## 页面怎么用

| 页面 | 可以演示的功能 |
|---|---|
| 概览 | Star 排名、语言分布、主题覆盖与重叠 |
| 技术趋势 | 按技术方向、语言、更新日期筛选，并查看两期比较 |
| 监控中心 | 点击「开始回放」，查看 WebSocket 接收条数、TPS 和 Star 滑动平均 |

正式展示批次包含 2,000 个不同仓库，两期共有 1,000 个仓库可以比较 Star。创建年份和 Star–Fork 散点使用 8 个详情样本。

## 答辩和阶段材料

- [期末报告 PDF](reports/期末/AI_GitHub_Analytics_Final_Report.pdf)
- [答辩 PPT](reports/期末/AI_GitHub_Analytics_Final_Defense.pptx)
- [演示视频 MP4](reports/期末/AI_GitHub_Analytics_Final_Demo.mp4)
- [复现图表及两期分析的命令](reports/期末/运行与答辩说明.md)
- [AI 协作记录](reports/期末/AI协作记录.md)和[Git 记录](reports/期末/Git记录.txt)
- [第二周采集](reports/第二周)、[第三周清洗与探索分析](reports/第三周)、[第四周大屏](reports/第四周)

提交包内包含两份正式批次的原始网页及 CSV、补采详情、处理后的数据、源码和生成好的图表。仓库中的源码也可直接浏览。
[早期试采与开发说明](reports/原型阶段运行说明.md)
