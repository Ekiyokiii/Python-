const chart = echarts.init(document.querySelector("#stream-chart"), "dark");
const start = document.querySelector("#start");
const stop = document.querySelector("#stop");
const status = document.querySelector("#status");
const metrics = document.querySelector("#metrics");
const anomalies = document.querySelector("#anomalies");
const axis = [];
const stars = [];
const forks = [];
const average = [];
let pendingFrame = 0;

chart.setOption({
  backgroundColor: "#111e36",
  animationDurationUpdate: 300,
  tooltip: { trigger: "axis" },
  legend: { data: ["Stars", "Forks", "Star 滑动平均"] },
  xAxis: { type: "category", name: "回放顺序" },
  yAxis: { type: "value", name: "计数" },
  series: ["Stars", "Forks", "Star 滑动平均"].map(name => ({name, type: "line", data: []}))
});
window.addEventListener("resize", () => chart.resize());

let socket;
let timer;
let retries = 0;
let finished = false;

function showPoint(event) {
  axis.push(event.repo_name);
  stars.push(event.stars);
  forks.push(event.forks);
  average.push(event.stats.mean_stars);
  if (!pendingFrame) {
    pendingFrame = requestAnimationFrame(() => {
      pendingFrame = 0;
      chart.setOption({ xAxis: { data: axis }, series: [
        { data: stars }, { data: forks }, { data: average }
      ] });
    });
  }
  metrics.textContent = `已收到 ${event.stats.count} 条 · ${event.stats.tps} TPS · Star 滑动平均 ${event.stats.mean_stars}`;
  if (event.stats.anomaly) {
    anomalies.textContent = `回放异常提示：${event.repo_name} 的 Star 数偏离此前窗口。`;
  }
}

function connect() {
  cancelAnimationFrame(pendingFrame);
  pendingFrame = 0;
  axis.length = stars.length = forks.length = average.length = 0;
  chart.setOption({ xAxis: { data: [] }, series: [{data: []}, {data: []}, {data: []}] });
  metrics.textContent = anomalies.textContent = "";
  start.disabled = true;
  stop.disabled = false;
  status.textContent = "正在连接…";
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const connection = new WebSocket(`${scheme}://${location.host}/ws/replay`);
  socket = connection;
  connection.addEventListener("open", () => {
    if (socket === connection) status.textContent = "已连接，正在回放";
  });
  connection.addEventListener("message", ({data}) => {
    if (socket !== connection) return;
    const event = JSON.parse(data);
    if (event.type === "ranking") showPoint(event);
    if (event.type === "complete" || event.type === "error") {
      finished = true;
      status.textContent = event.type === "complete" ? "回放完成" : event.message;
    }
  });
  connection.addEventListener("close", () => {
    if (socket !== connection) return;
    if (!finished && retries < 2) {
      retries += 1;
      status.textContent = `连接中断，2 秒后重试（${retries}/2）`;
      timer = setTimeout(connect, 2000);
      return;
    }
    if (!finished) status.textContent = "连接断开，可以重新开始回放。";
    start.disabled = false;
    stop.disabled = true;
  });
}

start.addEventListener("click", () => {
  finished = false;
  retries = 0;
  connect();
});

stop.addEventListener("click", () => {
  finished = true;
  clearTimeout(timer);
  const connection = socket;
  socket = undefined;
  if (connection) connection.close();
  status.textContent = "已断开连接";
  start.disabled = false;
  stop.disabled = true;
});
