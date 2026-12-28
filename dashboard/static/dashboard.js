"use strict";
const byId = id => document.getElementById(id);
const number = n => n == null ? "—" : Number(n).toLocaleString("zh-CN");
const ratio = (a,b) => b ? (100*a/b).toFixed(2)+"%" : "暂无";
const offline = byId("offline-data");
const day = iso => { const [y,m,d]=iso.split("-"); return y+" 年 "+Number(m)+" 月 "+Number(d)+" 日"; };
const dateLabel = dates => !dates?.length ? "日期未记录" :
  dates[0]===dates[1] ? day(dates[0]) : day(dates[0])+" 至 "+day(dates[1]);

function metrics(id,items) {
  byId(id).replaceChildren(...items.map(([label,value,foot]) => {
    const item=document.createElement("div");
    for (const [tag,txt] of [["span",label],["strong",value],["small",foot]]) {
      const part=document.createElement(tag);
      part.textContent=txt;
      item.append(part);
    }
    return item;
  }));
}

function fillTable(id,heads,records) {
  const table=byId(id), header=table.tHead, body=table.tBodies[0];
  header.replaceChildren();body.replaceChildren();
  const tr=header.insertRow();
  for(const label of heads) {
    const th=document.createElement("th");
    th.scope="col"; th.textContent=label;tr.append(th);
  }
  for(const cells of records) {
    const row=body.insertRow();
    for(const value of cells) row.insertCell().textContent=value;
  }
  table.hidden=!records.length;
}

function describe({study:s,comparison:c,repositories:repos}) {
  const topic=dateLabel(s.topic_dates), details=dateLabel(s.detail_dates);
  byId("scope").textContent=topic+" · GitHub 主题页采集 · 按仓库网址去重";
  metrics("overview-metrics",[
    ["样本仓库",number(s.repositories),"覆盖 "+s.topics_count+" 个技术方向"],
    ["主要语言为 Python",number(s.python_count),"占样本的 "+ratio(s.python_count,s.repositories)],
    ["近 30 天有更新",number(s.active_30_days),"采集前 30 天内更新过"],
    ["可比较两期 Star",number(c.stars_comparable),c.available?"两次采集都有 Star 记录":"当前仅加载一期"]
  ]);
  byId("study").textContent="以下图表使用 "+number(s.repositories)+" 个仓库的完整批次，独立于上方筛选。";
  byId("cluster-note").textContent=number(s.clustered_count)+" 个仓库参与聚类，按 Star 数和距上次更新的天数分组。";
  const pairs=repos.filter(r=>r.pair_stars!=null);
  const example=pairs.find(r=>r.repo_name==="ECC")||pairs[0];
  byId("detail-note").textContent = pairs.length ?
    details+" · 仅 "+pairs.length+" 个仓库同时记录了 Star 和 Fork。"+
    "例如 "+example.repo_name+" 在 "+topic+"的主题页有 "+number(example.stars)+" 颗 Star，补采详情时为 "+
    number(example.pair_stars)+" 颗。不同日期的数值分别保留。":
    "当前没有同时记录 Star 与 Fork 的仓库，不估算缺失值。";
  byId("year-note").textContent=number(s.created_count)+" 个仓库有创建日期，样本分布无法代表整个 GitHub。";
  byId("pair-note").textContent="同一次详情采集 · "+s.fork_stars_pairs+" 个样本"+
    (s.pearson_r==null?"，相关系数未估计。":" · 皮尔逊相关系数 "+s.pearson_r.toFixed(3));
  byId("detail-table").closest("details").hidden=!pairs.length;
  fillTable("detail-table",["仓库","主题页 Star","详情页 Star","详情页 Fork"],
    pairs.map(r=>[r.repo_name,number(r.stars),number(r.pair_stars),number(r.pair_forks)]));
  if (!c.available) {
    byId("period").textContent="当前仅有一个批次。可用 --baseline 指定较早的仓库表。";
    for(const elem of document.querySelectorAll("#compare article, #compare-kpis")) elem.hidden=true;
    return;
  }
  const [t1,t2]=c.dates.map(dateLabel);
  byId("period").textContent=t1+" 至 "+t2+" · 仅比较这两次实际采集，间隔不足一天时也不折算成日增长。";
  metrics("compare-kpis",[
    ["共同仓库",number(c.matched),"按去除大小写差异的网址匹配"],
    ["可比较 Star",number(c.stars_comparable),"两期均有记录"],
    ["仅后一期出现",number(c.followup_only),"不参与增长计算"],
    ["样本 Star 净变化",c.total_change>0?"+"+number(c.total_change):number(c.total_change),"只统计可比较的仓库"]
  ]);
  byId("comparison-status").textContent="仅显示 Star 增量为正的前 "+c.top_star_gains.length+" 个项目。";
  fillTable("comparison-table",["仓库","首期 Star","后期 Star","增加"],
    c.top_star_gains.map(r=>[r.repository,number(r.baseline),number(r.followup),"+"+number(r.change)]));
  const winner=c.top_star_gains[0];
  const leader=repos.filter(r=>r.stars!=="").sort((a,b)=>Number(b.stars)-Number(a.stars))[0];
  const same=leader && c.top_star_gains.find(r=>r.repository===leader.repo_url.toLowerCase().replace("https://github.com/",""));
  byId("answer").textContent= winner ?
    winner.repository+" 增加了 "+number(winner.change)+" 颗 Star，增量最高。"+
    (same && same!==winner ? "累计 Star 第一的 "+leader.repo_name+" 同期增加了 "+number(same.change)+" 颗。":"") :
    "当前没有可计算的正增量。";
  byId("coverage").textContent="只有首期记录的仓库有 "+number(c.baseline_only)+" 个，只有后期记录的有 "+number(c.followup_only)+
    " 个。少一次记录，差值就未知。不能把缺失的 Star 当成零，也不能据此推断仓库刚刚创建。";
  byId("fork-rule").textContent=c.forks_comparable ? "有 "+number(c.forks_comparable)+" 个仓库可以比较两期 Fork。" :
    "两期都没有可配对的 Fork 记录，暂不计算变化。详情页的 Fork 只用于同次采集的散点图。";
}

function navigate() {
  let key=location.hash.slice(1) || location.pathname.split("/").pop();
  if (!["overview","trends","monitor","compare"].includes(key)) key="overview";
  document.querySelectorAll("main>section").forEach(el=>el.hidden=el.id!==key);
  for(const a of document.querySelectorAll("nav a")) {
    if (a.hash==="#"+key) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  window.scrollTo(0,0);
  plots.visible();
  if (key==="monitor") monitorUI.resize();
}
async function load() {
  if (offline) return JSON.parse(offline.textContent);
  if (location.protocol==="file:") throw Error("请双击解压文件夹里的 Open.html，或运行 start_demo.cmd。");
  const keys=["study","repositories","comparison","charts"];
  return Object.fromEntries(await Promise.all(keys.map(async key=>{
    const resp=await fetch("/api/"+key,{cache:"no-store"});
    if (!resp.ok) throw Error("课堂数据没有加载成功。请完整解压压缩包或重新运行 run_demo.py。");
    return [key,await resp.json()];
  })));
}

window.addEventListener("DOMContentLoaded",async()=>{
  try {
    const data=await load();
    byId("source").textContent=offline?"离线文件 · 固定样本":"本地服务 · 固定样本";
    describe(data);
    const choose=bindFilters(data.repositories);
    plots.init(data.charts,data.study.repositories,choose);
    monitorUI.init(data.streams);
    navigate();
    byId("loading").hidden=true;
    window.addEventListener("hashchange",navigate);
    let pending;
    window.addEventListener("resize",()=>{
      clearTimeout(pending);
      pending=setTimeout(()=>{plots.visible();monitorUI.resize();},130);
    });
  } catch (e) {
    byId("loading").textContent="打开失败。"+e.message;
    byId("source").textContent="未加载";
    console.error(e);
  }
});
