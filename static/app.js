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
  // Expand / collapse all.
  var entry = document.querySelector(".entry");
  if (entry && entry.querySelectorAll("details").length > 1) {
    var b = document.createElement("button");
    var L = document.body.dataset; b.type = "button"; b.className = "toggle-all"; b.textContent = L.expand || "Alle ausklappen";
    b.addEventListener("click", function () {
      var all = entry.querySelectorAll("details"); var open = b.dataset.open !== "1";
      all.forEach(function (d) { d.open = open; });
      b.dataset.open = open ? "1" : "0"; b.textContent = open ? (L.collapse || "Alle einklappen") : (L.expand || "Alle ausklappen");
    });
    var h1 = entry.querySelector(".headword"); h1.parentNode.insertBefore(b, h1.nextSibling);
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
      var a = w.querySelector(".wotd-link");
      a.href = encodeURIComponent(list[i].w);
      a.querySelector("b").textContent = list[i].w; a.querySelector("span").textContent = list[i].t;
    } catch (e) {}
  }
})();
