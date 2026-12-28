// 图表数据、分组和统计由 Python / Pyecharts 生成。此处负责版式、图例和交互。
const plots = (() => {
  const palette = ["#11796d","#4969c7","#d59636","#8499aa","#7854b5","#dc7858","#c7d6dc"];
  const ink = "#283f50", muted = "#546b7b";
  const num = n => Number(n).toLocaleString("zh-CN");
  const instances = new Map();
  let source, total, choose, topCount;
  const line = { show:true, lineStyle:{ color:"#e6edef", type:"dashed" } };
  const axis = { type:"value", splitLine:line, axisLabel:{color:muted}, axisTick:{show:false} };
  const legend = { show:true, bottom:1, icon:"circle", itemWidth:10, itemHeight:10,
    textStyle:{color:muted,fontSize:12} };
  const toolbox = { show:true, top:0, right:3, itemSize:14, feature:{
    restore:{title:"还原"},saveAsImage:{title:"保存图片",pixelRatio:2,backgroundColor:"#fff"}
  }};
  const tooltip = { trigger:"item", renderMode:"richText", confine:true };
  const categories = data => ({ type:"category", data, axisTick:{show:false},
    axisLine:{show:false}, axisLabel:{color:ink, fontSize:12, interval:0} });
  const plain = s => ({...s,label:{show:false},animationDuration:300,silent:false});
  const base = { color:palette, tooltip, textStyle:{fontFamily:"Segoe UI, Microsoft YaHei, sans-serif",color:ink},
    animationDuration:280, animationDurationUpdate:220, grid:{top:30,right:28,bottom:35,left:66} };

  function bars(option, narrow, number) {
    const names = option.yAxis[0].data.slice().reverse();
    const values = option.series[0].data.slice().reverse();
    const ranks = number === undefined ? values : values.map((v,i) => i<number ? v : null);
    return { ...base, tooltip:{...tooltip,trigger:"axis",axisPointer:{type:"shadow"}},
      grid:{top:8,bottom:5,left:narrow?101:138,right:narrow?56:67},
      xAxis:{type:"value",show:false,max:Math.max(1,...values)},
      yAxis:{...categories(names),inverse:true,axisLabel:{color:ink,fontSize:narrow?11:13,overflow:"truncate",width:narrow?94:130}},
      series:[{...plain(option.series[0]),data:ranks,barWidth:narrow?15:20,
        showBackground:true,backgroundStyle:{color:"#f1f5f6",borderRadius:4},
        label:{show:true,position:"right",distance:6,color:ink,fontSize:narrow?11:13,fontWeight:600,formatter:p=>num(p.value)},
        itemStyle:{borderRadius:[0,4,4,0],color:p=>p.dataIndex===0?palette[0]:"#68b2a5"}}]};
  }
  function pie(option, chart) {
    const all = option.series[0].data;
    const pieces = all.slice(0,6);
    if (all.length>6) pieces.push({ name:"其余 " + (all.length-6) + " 种", value:all.slice(6).reduce((a,d)=>a+d.value,0) });
    document.getElementById("legend").replaceChildren(...pieces.map((item,i) => {
      const b=document.createElement("button"),dot=document.createElement("i"),name=document.createElement("span");
      const value=document.createElement("b"), share=document.createElement("span");
      dot.style.backgroundColor=palette[i];
      name.textContent=item.name;value.textContent=num(item.value);
      share.textContent=(100*item.value/total).toFixed(2).replace(/\.00$/,"")+"%";
      b.append(dot,name,value,share);
      b.disabled=i>=6;
      if (!b.disabled) b.onclick=()=>{choose(item.name);location.hash="trends"};
      b.onmouseenter=()=>chart.dispatchAction({type:"highlight",seriesIndex:0,dataIndex:i});
      b.onmouseleave=()=>chart.dispatchAction({type:"downplay",seriesIndex:0,dataIndex:i});
      return b;
    }));
    return {...base, tooltip:{...tooltip,formatter:"{b}\n{c} 个仓库  {d}%"},
      title:{text:num(total),subtext:"个仓库",itemGap:3,left:"center",top:"40%",textStyle:{fontSize:24,color:ink}},
      series:[{...plain(option.series[0]), data:pieces,radius:["58%","83%"],center:["50%","50%"],
        itemStyle:{borderColor:"#fff",borderWidth:2},labelLine:{show:false}}]};
  }

  function options(name, chart) {
    const o = source[name], series=o.series;
    const narrow=chart.getWidth()<430;
    if (name==="star_top5") return bars(o,narrow,topCount);
    if (name==="language_distribution") return pie(o,chart);
    if (name==="topic_coverage") return {...base,legend,grid:{left:79,right:18,top:7,bottom:55},
      xAxis:{...axis,minInterval:1}, yAxis:categories(o.yAxis[0].data),
      tooltip:{...tooltip,trigger:"axis",axisPointer:{type:"shadow"}},
      series:series.map((s,i)=>({...plain(s),barWidth:16, itemStyle:{color:i?palette[1]:palette[0]}}))};
    if (name==="topic_overlap") {
      const names=o.xAxis[0].data;
      return {...base,grid:{left:76,right:9,top:10,bottom:100},
        tooltip:{...tooltip,formatter:p=>names[p.value[0]]+" × "+names[p.value[1]]+"\n"+p.value[2]+" 个仓库"},
        visualMap:{...o.visualMap,itemHeight:125,itemWidth:11,orient:"horizontal",bottom:0,
          inRange:{color:["#eef6f7","#93cebf","#0d7165"]}},
        xAxis:{...categories(names),axisLabel:{fontSize:narrow?10:11,rotate:narrow?58:38,interval:0}},
        yAxis:{...categories(names),inverse:true},
        series:[{...plain(series[0]),itemStyle:{borderWidth:2,borderColor:"#fff",borderRadius:3},
          label:{show:!narrow,fontSize:11,formatter:p=>p.value[2]}}]};
    }
    if (name==="creation_trend") return {...base,toolbox,
      xAxis:categories(o.xAxis[0].data),yAxis:{...axis,minInterval:1},
      grid:{left:38,top:60,bottom:35,right:12},
      series:[{...plain(series[0]),symbolSize:8,label:{show:true,position:"top"},areaStyle:{opacity:.08}}]};
    if (name==="stars_forks") return {...base,toolbox,
      xAxis:{...axis,name:"Star",nameLocation:"middle",nameGap:28,axisLabel:{hideOverlap:true,formatter:num}},
      yAxis:{...axis,name:"Fork",axisLabel:{formatter:num}},grid:{top:36,right:22,left:60,bottom:48},
      tooltip:{...tooltip,formatter:p=>p.name+"\nStar  "+num(p.value[0])+"\nFork  "+num(p.value[1])},
      series:[{...plain(series[0]),symbolSize:13,itemStyle:{color:palette[1],opacity:.85}}]};
    if (name==="star_boxplot") return {...base,toolbox,
      xAxis:{...categories(o.xAxis[0].data),axisLabel:{interval:0,rotate:36,fontSize:11}},
      yAxis:{...axis,name:"Star"},grid:{top:34,right:15,left:62,bottom:92},
      dataZoom:[{type:"inside",start:0,end:narrow?21:44},{type:"slider",height:14,bottom:14,start:0,end:narrow?21:44}],
      series:series.map(plain)};
    if (name==="topic_words") return {...base,series:[{...plain(series[0]),top:"2%",bottom:"2%",width:"96%",height:"96%",
      sizeRange:[12,narrow?30:42],rotationRange:[0,0],data:series[0].data.map((r,i)=>({...r,textStyle:{color:palette[i%6]}}))}]};
    if (name==="clusters") return {...base,toolbox,legend,
      xAxis:{...axis,type:"log",min:1,name:"Star（对数轴）",nameLocation:"middle",nameGap:28,axisLabel:{hideOverlap:true}},
      yAxis:{...axis,name:"距更新天数"},grid:{left:55,right:26,top:38,bottom:80},
      tooltip:{...tooltip,formatter:p=>p.seriesName+"\nStar  "+num(p.value[0])+"\n距上次更新 "+p.value[1].toFixed(1)+" 天"},
      dataZoom:[{type:"inside"}],series:series.map(s=>({...plain(s),symbolSize:6,itemStyle:{opacity:.7}}))};
    if (name==="activity_timeline") {
      return {baseOption:{...base,timeline:{...o.baseOption.timeline,left:8,right:14,bottom:6,
        label:{fontSize:11},controlStyle:{showPrevBtn:false,showNextBtn:false},data:["近 7 天","超过 7 天至 30 天","超过 30 天"]}},
        options:o.options.map(item=>{
          const v=bars(item,narrow);
          v.grid.top=28;v.grid.bottom=64;
          v.title={text:item.title[0].subtext,left:0,textStyle:{color:muted,fontSize:12,fontWeight:400}};
          return v;
        })};
    }
  }
  function render(name) {
    const el=document.getElementById(name);
    if (!el || !el.clientWidth || !source) return;
    const o=source[name];
    if (!o || (o.series && !o.series.some(s=>s.data?.length)) ||
        (name==="activity_timeline" && !o.options.some(item=>item.series.some(s=>s.data?.length)))) {
      el.classList.add("empty");el.textContent="这个批次没有足够的数据。";return;
    }
    let chart=instances.get(name);
    if (!chart) {
      chart=echarts.init(el);
      instances.set(name,chart);
      if(name==="language_distribution") chart.on("click",p=>{
        if(p.dataIndex<6) { choose(p.name); location.hash="trends"; }
      });
    } else chart.resize();
    const config=options(name,chart);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) config.animation=false;
    chart.setOption(config,true);
  }
  function visible() {
    if (source) for (const name of Object.keys(source)) render(name);
  }
  return { init(charts, count, filter) {source=charts;total=count;choose=filter;}, visible,
    showTop(n){topCount=n;render("star_top5")} };
})();
