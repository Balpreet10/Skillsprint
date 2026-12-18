(function () {
  var d = JSON.parse(document.getElementById("d").textContent);
  var ind = "#4f46e5", teal = "#0e9f8e", grid = { color: "#e3e8ee" };
  function chart(id, cfg) { new Chart(document.getElementById(id), cfg); }
  chart("c1", { type: "line", data: { labels: d.labels, datasets: [
    { label: "Sign-ups", data: d.signups, borderColor: ind, tension: .3 },
    { label: "Analyses", data: d.runs, borderColor: teal, tension: .3 }] },
    options: { scales: { y: { beginAtZero: true, ticks: { precision: 0 }, grid: grid }, x: { grid: { display: false } } } } });
  chart("c2", { type: "bar", data: { labels: d.gaps.map(function (x) { return x[0]; }), datasets: [{ label: "Users missing it", data: d.gaps.map(function (x) { return x[1]; }), backgroundColor: ind }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { precision: 0 }, grid: grid }, y: { grid: { display: false } } } } });
  chart("c3", { type: "bar", data: { labels: d.roles.map(function (x) { return x[0]; }), datasets: [{ label: "Analyses", data: d.roles.map(function (x) { return x[1]; }), backgroundColor: teal }] },
    options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 }, grid: grid }, x: { grid: { display: false } } } } });
  chart("c4", { type: "doughnut", data: { labels: ["0-24%", "25-49%", "50-74%", "75-100%"], datasets: [{ data: d.buckets, backgroundColor: ["#e5484d", "#f5a524", "#4f46e5", "#168a5b"] }] },
    options: { plugins: { legend: { position: "bottom" } } } });
})();
