# GitHub 网页数据源核查

核查日期为 2026 年 11 月 30 日。范围是未登录的 GitHub AI 主题页及页面列出的一个公开仓库首页。

## 访问规则

- `robots.txt` 开头给出了爬取咨询入口。检查的两个无查询参数 URL 未命中所查组的禁止路径。规则同时禁止访问仓库的 `/forks` 与 `/stargazers` 列表等路径。正式采集前需要按实际爬虫标识、路径和查询参数逐项核对。[GitHub robots.txt](https://github.com/robots.txt)
- 可接受使用政策第 7 节允许研究人员为研究使用公开、非个人信息，并要求由此产生的出版物开放获取。第 4 节限制过量的自动化批量活动和服务器负载。服务条款 C 节要求遵守可接受使用政策。[GitHub 可接受使用政策](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies) · [GitHub 服务条款](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#c-acceptable-use)
- 本次对两个公开页面各做一次 HTML 结构检查，均返回 HTTP 200。计划中的两轮 1,000–3,000 条采样规模和请求安排仍待确认。团队可向 GitHub 说明课程用途、候选 URL、每轮预计请求量、请求间隔、字段与成果发布安排，并向老师确认相应的采集方案。[GitHub 爬取咨询入口](https://support.github.com?tags=dotcom-robots)

## 单页结构检查

主题首页包含 20 个仓库卡片。分页表单使用 GET 并带 `page` 参数，本次只检查了表单结构。仓库样本为 AutoGPT。下表记录单个样本的字段证据与限制。[AI 主题页](https://github.com/topics/artificial-intelligence) · [AutoGPT 仓库首页](https://github.com/Significant-Gravitas/AutoGPT)

| 字段 | 样本结果 |
| --- | --- |
| `repo_name`、`repo_url` | 主题卡片 `article` 内的 `h3` 含仓库名称与仓库链接。 |
| `description` | 主题卡片中的段落。 |
| `language` | 主题卡片的 `[itemprop=programmingLanguage]`；样本显示单个主要语言。 |
| `stars` | 样本卡片的 Stars 计数元素有精确值属性，页面可见文本为缩写。 |
| `forks` | 仓库首页可见文本为缩写，页面内嵌结构数据含精确的 `forksCount`。 |
| `open_issues` | 仓库首页 Issues 标签有计数，后续需抽查它与开放 Issue 列表的口径，并处理未启用 Issues 的仓库。 |
| `created_at` | 仓库首页的页面内嵌结构数据含 `createdAt`。 |
| `updated_at` | 主题卡片 `relative-time` 的 `datetime` 对应卡片的 Updated 字段。GitHub 的具体更新时间定义仍待核对。 |
| `license` | 样本 README 的表格中有 MIT 许可链接，仓库级许可证及其适用范围仍待核实。 |
| `topics` | 主题卡片的 `a.topic-tag`。 |
| `snapshot_time` | 由正式采集程序记录实际获取时间，建议使用带时区的 UTC。 |

页面内嵌结构数据随仓库首页 HTML 返回。分页可达性、各主题覆盖范围、字段普适性与采样偏差需要进一步检查。此次结构检查未生成采集 CSV，也未计入 T1 或 T2。
