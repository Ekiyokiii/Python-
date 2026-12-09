const topicFilter = document.querySelector("#topic-filter");
const languageFilter = document.querySelector("#language-filter");
const startDate = document.querySelector("#start-date");
const endDate = document.querySelector("#end-date");
const count = document.querySelector("#filter-count");
const list = document.querySelector("#filtered-repos");
const empty = document.querySelector("#filter-empty");

fetch("/api/repositories").then(response => {
  if (!response.ok) throw new Error();
  return response.json();
}).then(source => {
  const rows = source.map(row => ({
    ...row,
    language: row.language || "未标注",
    topics: row.sample_topics.split("|").filter(Boolean),
    date: row.updated_at.slice(0, 10),
    starCount: row.stars === "" || row.stars == null ? null : Number(row.stars),
  })).sort((a, b) => (b.starCount ?? -1) - (a.starCount ?? -1));

  for (const option of [...new Set(rows.flatMap(row => row.topics))].sort()) {
    topicFilter.add(new Option(option, option));
  }
  for (const option of [...new Set(rows.map(row => row.language))].sort()) {
    languageFilter.add(new Option(option, option));
  }

  function showResults() {
    const matches = rows.filter(row =>
      (!topicFilter.value || row.topics.includes(topicFilter.value)) &&
      (!languageFilter.value || row.language === languageFilter.value) &&
      (!startDate.value || row.date >= startDate.value) &&
      (!endDate.value || (row.date && row.date <= endDate.value))
    );
    const displayed = matches.filter(row => row.starCount !== null).slice(0, 10);
    const maximum = displayed[0]?.starCount || 1;
    count.textContent = `匹配 ${matches.length} 个仓库，按 Star 显示前 ${displayed.length} 个。`;
    empty.hidden = displayed.length > 0;
    empty.textContent = matches.length ? "匹配的仓库缺少 Star 数据。" : "没有符合当前条件的仓库。";
    list.replaceChildren(...displayed.map(row => {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.className = "ranking-label";
      const value = document.createElement("span");
      value.className = "ranking-value";
      value.textContent = `${row.starCount.toLocaleString("zh-CN")} Stars`;
      label.append(`${row.repo_name} · ${row.language}`, value);
      const track = document.createElement("div");
      track.className = "ranking-track";
      track.setAttribute("aria-hidden", "true");
      const bar = document.createElement("span");
      bar.className = "ranking-bar";
      bar.style.width = `${row.starCount / maximum * 100}%`;
      track.append(bar);
      item.append(label, track);
      return item;
    }));
  }

  for (const input of [topicFilter, languageFilter, startDate, endDate]) {
    input.addEventListener("change", showResults);
  }
  showResults();
}).catch(() => {
  count.textContent = "尚未生成仓库数据。";
});
