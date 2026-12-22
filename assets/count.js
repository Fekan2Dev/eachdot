// Each Dot visitor counting: cookie-free totals in GoatCounter (goatcounter.com). Stores nothing on the device.
// Sends the page path, page title, where the visit came from, and taps on: PDF downloads, email sign-ups, WhatsApp, social links, video plays.
// Never sends an email address. Off when the browser asks not to be tracked, and off everywhere except the live site.
(function () {
  var me = document.currentScript, to = me && me.getAttribute("data-to");
  if (!to || navigator.globalPrivacyControl || navigator.doNotTrack === "1") return;
  var live = location.hostname === "eachdot.org";
  function send(o) {
    if (!live) { (window.edCounted = window.edCounted || []).push(o); return; }   // preview: list only, nothing sent
    o.rnd = Math.random().toString(36).slice(2);
    fetch(to + "?" + new URLSearchParams(o), { mode: "no-cors", keepalive: true, credentials: "omit", referrerPolicy: "no-referrer" }).catch(function () {});
  }
  function event(name) { send({ p: name, t: name, e: "true", r: location.pathname }); }
  window.edCount = event;

  // Our own links can carry ?from=instagram, because apps often hide where a visit came from.
  var from = (new URLSearchParams(location.search).get("from") || "").replace(/[^a-z0-9-]/gi, "").slice(0, 30), ref = "";
  if (!from && document.referrer) { try { var u = new URL(document.referrer); if (u.host !== location.host) ref = u.origin + u.pathname; } catch (x) {} }
  send({ p: location.pathname, t: document.title, r: from || ref, s: screen.width + "," + screen.height + "," + (window.devicePixelRatio || 1) });

  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
    var h = a.href, m;
    if (a.classList.contains("dl-get")) return;   // opens the email box or starts the file; the file itself is counted
    if (/\.pdf($|[?#])/.test(h)) event("download-" + decodeURIComponent(h.split("/").pop().split(/[?#]/)[0]).replace(/\.pdf$/, ""));
    else if (h.indexOf("whatsapp.com/channel") > 0) event("whatsapp-channel");
    else if ((m = h.match(/^https:\/\/www\.(instagram|facebook|tiktok|linkedin)\.com\//))) event("social-" + m[1]);
    else if (h.indexOf("youtube.com/@eachdot") > 0) event("social-youtube");
  }, true);
  document.addEventListener("submit", function (e) {
    if (/^https:\/\/app\.kit\.com\//.test(e.target.action) && e.target.checkValidity()) event("email-signup");
  }, true);
})();
