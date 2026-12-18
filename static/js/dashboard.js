(function () {
  var rows = JSON.parse(document.getElementById("trendData").textContent);
  Chart.defaults.color = "#93a0bd";
  new Chart(document.getElementById("trend"), {
    type: "line",
    data: { labels: rows.map(function (r) { return r.label; }), datasets: [
      { label: "Role match %", data: rows.map(function (r) { return r.match; }), borderColor: "#19d3c5", backgroundColor: "rgba(25,211,197,.15)", fill: true, tension: .35 },
      { label: "Resume score", data: rows.map(function (r) { return r.ats; }), borderColor: "#7c5cff", tension: .35 }] },
    options: { scales: { y: { min: 0, max: 100, grid: { color: "rgba(255,255,255,.08)" } }, x: { grid: { display: false } } }, plugins: { legend: { labels: { color: "#eaf0ff" } } } }
  });
})();
