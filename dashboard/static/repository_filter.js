const topicFilter = document.querySelector("#topic-filter");
const languageFilter = document.querySelector("#language-filter");
const startDate = document.querySelector("#start-date");
const endDate = document.querySelector("#end-date");
const count = document.querySelector("#filter-count");
const list = document.querySelector("#filtered-repos");

fetch("/api/repositories").then(response => {
  if (!response.ok) throw new Error();
  return response.json();
}).then(source => {
  const rows = source.map(row => ({
    ...row,
    language: row.language || "未标注",
    topics: row.sample_topics.split("|").filter(Boolean),
    date: row.updated_at.slice(0, 10),
  })).sort((a, b) => Number(b.stars || -1) - Number(a.stars || -1));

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
    const displayed = matches.slice(0, 10);
    count.textContent = `匹配 ${matches.length} 个仓库，按 Star 显示前 ${displayed.length} 个。`;
    list.replaceChildren(...displayed.map(row => {
      const item = document.createElement("li");
      item.textContent = `${row.repo_name} · ${row.language} · ${row.stars || "—"} Stars`;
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
