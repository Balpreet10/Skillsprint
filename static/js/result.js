// Result page: animated rings, radar chart, what-if simulator, saved roadmap progress.
(function () {
  var data = JSON.parse(document.getElementById("data").textContent);
  var C = 2 * Math.PI * 52;
  function ring(id, numId) {
    var r = document.getElementById(id), v = +r.dataset.value, fg = r.querySelector(".fg"), num = document.getElementById(numId);
    fg.style.strokeDasharray = C; fg.style.strokeDashoffset = C;
    requestAnimationFrame(function () { requestAnimationFrame(function () { fg.style.strokeDashoffset = C * (1 - v / 100); }); });
    var t0 = null;
    (function tick(t) { if (t0 === null) t0 = t; var p = Math.min((t - t0) / 1100, 1); num.textContent = Math.round(v * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(tick); })(performance.now());
  }
  ring("matchRing", "matchNum");
  ring("atsRing", "atsNum");
  var atsFg = document.querySelector("#atsRing .fg"); atsFg.style.stroke = "#3ddc97";

  // radar
  if (window.Chart) {
    var labels = Object.keys(data.cats), vals = labels.map(function (k) { return data.cats[k]; });
    Chart.defaults.color = "#93a0bd";
    new Chart(document.getElementById("radar"), {
      type: "radar",
      data: { labels: labels, datasets: [{ label: "Coverage %", data: vals, backgroundColor: "rgba(124,92,255,.25)", borderColor: "#19d3c5", pointBackgroundColor: "#19d3c5", borderWidth: 2 }] },
      options: { scales: { r: { min: 0, max: 100, ticks: { display: false, stepSize: 25 }, grid: { color: "rgba(255,255,255,.1)" }, angleLines: { color: "rgba(255,255,255,.1)" }, pointLabels: { color: "#eaf0ff", font: { size: 12 } } } }, plugins: { legend: { display: false } } }
    });
  }

  // what-if
  var bar = document.getElementById("simBar"), num = document.getElementById("simNum");
  function sim() {
    var add = 0; document.querySelectorAll("#gapChips .chip[aria-pressed=true]").forEach(function (c) { add += +c.dataset.w; });
    var pct = Math.round((data.got + add) * 100 / (data.total || 1));
    bar.style.width = pct + "%"; num.textContent = pct + "%";
  }
  document.querySelectorAll("#gapChips .chip").forEach(function (c) {
    c.addEventListener("click", function () { c.setAttribute("aria-pressed", c.getAttribute("aria-pressed") === "true" ? "false" : "true"); sim(); });
  });

  // roadmap progress
  var road = document.getElementById("road");
  if (road) {
    var done = JSON.parse(road.dataset.done || "[]"), boxes = road.querySelectorAll("input[type=checkbox]"), pb = document.getElementById("progBar");
    function paint() {
      var n = 0; boxes.forEach(function (b) { var d = b.checked; if (d) n++; b.closest(".step").classList.toggle("done", d); });
      pb.style.width = Math.round(n * 100 / boxes.length) + "%";
    }
    boxes.forEach(function (b) {
      b.checked = done.indexOf(b.dataset.skill) !== -1;
      b.addEventListener("change", function () {
        paint();
        fetch(road.dataset.url, {
          method: "POST", headers: { "Content-Type": "application/json", "X-CSRF-Token": document.querySelector("input[name=_csrf]") ? document.querySelector("input[name=_csrf]").value : "" },
          body: JSON.stringify({ skill: b.dataset.skill, done: b.checked })
        }).then(function (r) { if (!r.ok) throw 0; }).catch(function () { b.checked = !b.checked; paint(); alert("Could not save. Check your connection."); });
      });
    });
    paint();
  }
})();
