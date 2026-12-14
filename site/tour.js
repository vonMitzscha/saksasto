/* Scroll tour: the step in the middle of the viewport is active; the sticky phone shows its
   screen. Without this script (or IntersectionObserver) every step keeps its own inline phone. */
(function () {
  if (!("IntersectionObserver" in window)) return;
  var steps = [].slice.call(document.querySelectorAll(".tour-step"));
  var screens = [].slice.call(document.querySelectorAll(".tour-screen"));
  if (!steps.length) return;
  document.documentElement.classList.add("js");
  function show(i) {
    steps.forEach(function (s, j) { s.classList.toggle("is-active", j === i); });
    screens.forEach(function (s, j) { s.classList.toggle("is-active", j === i); });
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) show(steps.indexOf(e.target)); });
  }, { rootMargin: "-45% 0px -50% 0px" });
  steps.forEach(function (s) { io.observe(s); });
})();
