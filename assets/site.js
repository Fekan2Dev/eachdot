/* Each Dot: small helpers. Every page works without this file. */
(function () {
  var KEY = "eachdot-seen", seen = [];
  try { seen = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) {}
  var film = document.querySelector("[data-film]");
  if (film) {
    var s = film.getAttribute("data-film");
    if (seen.indexOf(s) < 0) { seen.push(s); try { localStorage.setItem(KEY, JSON.stringify(seen)); } catch (e) {} }
  }
  // series progress dots
  document.querySelectorAll("[data-series]").forEach(function (box) {
    var dots = box.querySelectorAll("a[data-slug]"), n = 0;
    dots.forEach(function (a) { if (seen.indexOf(a.getAttribute("data-slug")) >= 0) { a.classList.add("seen"); n++; } });
    var c = box.querySelector("[data-count]");
    if (c && n) c.textContent = n + " of " + dots.length + " seen";
  });
  // random film
  document.querySelectorAll("[data-random]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      fetch(a.getAttribute("href").replace(/films\/?$/, "") + "sitemap.xml").then(function (r) { return r.text(); }).then(function (t) {
        var urls = (t.match(/<loc>[^<]+\/films\/[^<]+<\/loc>/g) || []).map(function (x) { return x.slice(5, -6); });
        if (urls.length) location.href = urls[Math.floor(Math.random() * urls.length)];
      });
      e.preventDefault();
    });
  });
  // filters on the films page
  var grid = document.querySelector("[data-grid]");
  if (grid) {
    var btns = document.querySelectorAll("[data-filter]");
    function apply(f) {
      btns.forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-filter") === f); });
      grid.querySelectorAll(".card").forEach(function (c) {
        c.hidden = f !== "all" && (" " + c.getAttribute("data-topics") + " ").indexOf(" " + f + " ") < 0;
      });
    }
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-filter"); apply(f);
        history.replaceState(null, "", f === "all" ? location.pathname : "#" + f);
      });
    });
    var h = location.hash.slice(1);
    if (h === "bangladesh-explained") h = "films";
    if (h && document.querySelector('[data-filter="' + h + '"]')) apply(h);
  }
  // copy citation
  document.querySelectorAll("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var t = document.getElementById(b.getAttribute("data-copy")).textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
        b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1800);
      }, function () {});
    });
  });
})();
