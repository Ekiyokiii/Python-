# 四人共用的试采数据

`pilot_20261201/` 是 2026 年 12 月 1 日的试采副本，供组员复现分析和大屏。新增正式批次时另建目录，保留这批数据的原始口径。

| 文件 | 内容 |
| --- | --- |
| `repositories.csv` | 117 个去重仓库，用于语言分布和 Star 排名 |
| `topic_memberships.csv` | 160 条主题归属，用于主题覆盖和重叠计算 |
| `repository_details.csv` | 8 个仓库首页的详情，包含同页取得的 Star、Fork 和观测时间 |
| `topic_manifest.json`、`detail_manifest.json` | 请求地址、批次时间和原始 HTML 文件名 |

原始 HTML 可从项目交付 ZIP 中的 `data/raw/` 按清单查找。统计字段的空值表示本次未获得有效值。

在仓库根目录安装依赖后，用下面的命令重建演示。该步骤只读共享数据。

```powershell
.\.venv\Scripts\python.exe .\run_demo.py --pilot .\data\shared\pilot_20261201 --details .\data\shared\pilot_20261201\repository_details.csv
```

运行 `start_demo.cmd`，随后打开 `http://127.0.0.1:8000/`。生成的 CSV 和图表写入当前电脑的 `data/processed/` 与 `dashboard/generated/`。
