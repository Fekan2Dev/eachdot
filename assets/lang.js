/* Each Dot: keeps the language you picked. Loaded in the head, so an English page changes to its twin before it shows.
   The choice is saved in this browser only (localStorage, no cookie, nothing sent anywhere). */
(function () {
  var KEY = "eachdot-lang", ALL = ["bn", "hi", "ur"], me = document.currentScript, pick = "";
  try { pick = localStorage.getItem(KEY) || ""; } catch (e) {}
  var to = me && ALL.indexOf(pick) >= 0 && me.getAttribute("data-" + pick);
  if (to) location.replace(new URL(to, location.href).href + location.search + location.hash);
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[hreflang]"), l = a && a.getAttribute("hreflang");
    if (l && (l === "en" || ALL.indexOf(l) >= 0)) try { localStorage.setItem(KEY, l); } catch (x) {}
  }, true);
})();
