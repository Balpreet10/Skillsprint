// Interactive role explorer on the landing page.
(function () {
  var chips = document.getElementById("roleChips"), box = document.getElementById("roleDetail");
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
  function show(role, btn) {
    chips.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b === btn ? "true" : "false"); });
    box.textContent = "";
    box.appendChild(el("h3", null, role.title));
    box.appendChild(el("p", "mute", role.blurb));
    var cats = {};
    role.skills.forEach(function (s) { (cats[s.category] = cats[s.category] || []).push(s); });
    Object.keys(cats).forEach(function (c) {
      box.appendChild(el("div", "mute", c)).style.cssText = "font-size:12px;text-transform:uppercase;letter-spacing:.08em;margin-top:14px";
      var row = el("div");
      cats[c].forEach(function (s) {
        var p = el("span", "skill-pill"); p.appendChild(document.createTextNode(s.name));
        var w = el("span", "w"); for (var i = 1; i <= 3; i++) w.appendChild(el("i", i <= s.weight ? "on" : ""));
        p.appendChild(w); row.appendChild(p);
      });
      box.appendChild(row);
    });
    var a = el("a", "btn sm", "Check my resume for " + role.title); a.href = "/analyze?role=" + role.id; a.style.marginTop = "18px";
    box.appendChild(a);
  }
  fetch("/api/roles").then(function (r) { return r.json(); }).then(function (roles) {
    roles.forEach(function (r, i) {
      var b = el("button", "role-chip", r.title); b.type = "button";
      b.addEventListener("click", function () { show(r, b); });
      chips.appendChild(b); if (i === 0) show(r, b);
    });
  }).catch(function () { box.textContent = "Could not load roles. Refresh to try again."; });
})();
