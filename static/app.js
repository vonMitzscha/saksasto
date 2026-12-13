/* Saksasto: small progressive enhancements. Everything works without JS. */
(function () {
  var store = {
    get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) {} }
  };
  // Remember open/closed state of collapsible blocks per kind (e.g. "always show inflection").
  document.querySelectorAll("details[data-persist]").forEach(function (d) {
    var key = "saksasto:" + d.getAttribute("data-persist");
    var v = store.get(key);
    if (v === "1") d.open = true;
    if (v === "0") d.open = false;
    d.addEventListener("toggle", function () { store.set(key, d.open ? "1" : "0"); });
  });
  // Expand / collapse all: a quiet button at the end of each table of contents.
  var entry = document.querySelector(".entry");
  var tocs = document.querySelectorAll(".toc");
  if (entry && tocs.length && entry.querySelectorAll("details").length > 1) {
    var L = document.body.dataset, open = false, buttons = [];
    var toggle = function () {
      open = !open;
      entry.querySelectorAll("details").forEach(function (d) { d.open = open; });
      buttons.forEach(function (b) { b.textContent = open ? (L.collapse || "Alle einklappen") : (L.expand || "Alle ausklappen"); });
    };
    tocs.forEach(function (toc) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "toggle-all"; b.textContent = L.expand || "Alle ausklappen";
      b.addEventListener("click", toggle); toc.appendChild(b); buttons.push(b);
    });
  }
  // Jump targets: open the collapsible and select the homograph tab that contains them.
  function reveal(id) {
    var el = id && document.getElementById(id);
    if (!el) return;
    var panel = el.closest(".tab-panel");
    if (panel) { var r = document.getElementById("hg" + panel.id.replace("h", "")); if (r) r.checked = true; }
    if (el.tagName === "DETAILS") el.open = true;
    el.scrollIntoView();
  }
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (ev) { ev.preventDefault(); reveal(a.getAttribute("href").slice(1)); });
  });
  if (location.hash) reveal(location.hash.slice(1));
  // Word of the day: pick by date from an embedded list.
  var w = document.querySelector(".wotd[data-words]");
  if (w) {
    try {
      var list = JSON.parse(w.getAttribute("data-words"));
      var d = new Date(); var i = (d.getFullYear() * 372 + d.getMonth() * 31 + d.getDate()) % list.length;
      var a = w.querySelector(".wotd-link"), it = list[i];
      a.href = encodeURIComponent(it.w) + (/\.html$/.test(location.pathname) ? ".html" : "");
      var set = function (sel, v) { var el = a.querySelector(sel); if (el) { el.textContent = v || ""; el.hidden = !v; } };
      set(".wotd-word", it.w); set(".wotd-pos", it.p); set(".wotd-tr", it.t); set(".wotd-gloss", it.g);
    } catch (e) {}
  }
})();
