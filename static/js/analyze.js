// Upload tabs, drag and drop, and a busy state on submit.
(function () {
  var tabs = document.querySelectorAll(".tabs button"), pf = document.getElementById("p-file"), pt = document.getElementById("p-text");
  tabs.forEach(function (b) {
    b.addEventListener("click", function () {
      tabs.forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
      var file = b.dataset.tab === "file"; pf.hidden = !file; pt.hidden = file;
      if (!file) document.getElementById("resume").value = ""; else pt.querySelector("textarea").value = "";
    });
  });
  var drop = document.getElementById("drop"), input = document.getElementById("resume"),
      title = document.getElementById("dropTitle"), sub = document.getElementById("dropSub");
  function picked() {
    var f = input.files[0]; if (!f) return;
    if (f.size > 5 * 1024 * 1024) { title.textContent = "That file is over 5 MB"; input.value = ""; return; }
    title.textContent = f.name; sub.textContent = (f.size / 1024).toFixed(0) + " KB · ready to analyse";
  }
  input.addEventListener("change", picked);
  ["dragenter", "dragover"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("over"); }); });
  ["dragleave", "drop"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("over"); }); });
  drop.addEventListener("drop", function (e) { if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; picked(); } });
  document.getElementById("aform").addEventListener("submit", function () {
    var go = document.getElementById("go"); go.disabled = true; go.textContent = "Analysing…";
  });
})();
