/* Each Dot globe: Natural Earth land as dots on a sphere. Every country a film talks about, or has in its data,
   gets a yellow dot; tap one for the list of films. Drag to turn. The globe only animates while it is on screen. */
(function () {
  var c = document.querySelector("canvas.globe");
  if (!c || !c.getContext) return;
  var ctx = c.getContext("2d"), box = c.parentNode;
  var data = JSON.parse(c.getAttribute("data-pins") || "{}"), films = data.f || [], pins = data.c || [];
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var D = Math.PI / 180, pts = [], lon0 = 88, lat0 = 20, drag = null, hover = -1, sel = -1, raf = 0, idle = 0, W = 0, R = 0, seen = true;
  var maxN = pins.reduce(function (m, p) { return Math.max(m, p.f.length); }, 1);
  var top = pins.slice().sort(function (a, b) { return b.f.length - a.f.length; }).slice(0, 6);
  top.forEach(function (p) { p.top = true; });
  var card = document.createElement("div"); card.className = "gcard"; card.hidden = true; box.appendChild(card);

  function size() {
    var r = c.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = r.width; c.width = r.width * dpr; c.height = r.width * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); R = W * 0.44;
  }
  function proj(lat, lon) {
    var p = lat * D, l = (lon - lon0) * D, p0 = lat0 * D;
    var x = Math.cos(p) * Math.sin(l);
    var y = Math.cos(p0) * Math.sin(p) - Math.sin(p0) * Math.cos(p) * Math.cos(l);
    var z = Math.sin(p0) * Math.sin(p) + Math.cos(p0) * Math.cos(p) * Math.cos(l);
    return [W / 2 + R * x, W / 2 - R * y, z];
  }
  function rad(p) { return (p.f.length < 3 ? 1.7 : 2.4 + 4 * Math.sqrt(p.f.length / maxN)) * (W / 520 + .35); }
  function draw() {
    ctx.clearRect(0, 0, W, W);
    var g = ctx.createRadialGradient(W / 2 - R * .35, W / 2 - R * .4, R * .1, W / 2, W / 2, R);
    g.addColorStop(0, "#16294A"); g.addColorStop(1, "#0B1424");
    ctx.beginPath(); ctx.arc(W / 2, W / 2, R, 0, 7); ctx.fillStyle = g; ctx.fill();
    ctx.lineWidth = 1; ctx.strokeStyle = "rgba(231,240,249,.18)"; ctx.stroke();
    ctx.strokeStyle = "rgba(46,95,176,.22)";
    for (var la = -60; la <= 60; la += 30) line(function (t) { return [la, t]; });
    for (var lo = -180; lo < 180; lo += 30) line(function (t) { return [t / 2, lo]; });
    var s = Math.max(1.1, W / 330);
    for (var i = 0; i < pts.length; i++) {
      var q = proj(pts[i][0], pts[i][1]);
      if (q[2] <= 0) continue;
      ctx.fillStyle = "rgba(78,132,222," + (0.25 + 0.75 * q[2]).toFixed(2) + ")";
      ctx.fillRect(q[0] - s / 2, q[1] - s / 2, s, s);
    }
    var lab = [];
    pins.forEach(function (p, k) {
      var q = proj(p.lat, p.lon); p._q = q;
      if (q[2] <= 0.05) return;
      var on = k === hover || k === sel, r = rad(p) * (on ? 1.35 : 1);
      ctx.globalAlpha = (p.f.length < 3 && !on ? 0.55 : 1) * (0.35 + 0.65 * q[2]);
      if (p.top || on) { ctx.beginPath(); ctx.arc(q[0], q[1], r * 1.8, 0, 7); ctx.strokeStyle = "rgba(231,240,249,.7)"; ctx.lineWidth = 1.2; ctx.stroke(); }
      ctx.beginPath(); ctx.arc(q[0], q[1], r, 0, 7); ctx.fillStyle = on ? "#FFFFFF" : "#FFD800"; ctx.fill();
      ctx.globalAlpha = 1;
      if ((on || p.top) && q[2] > 0.35) lab.push([p, q, r, on]);
    });
    ctx.font = "500 " + Math.max(11, W / 44) + "px 'IBM Plex Mono', 'Noto Sans Bengali', 'Kohinoor Bangla', 'Noto Sans Devanagari', 'Kohinoor Devanagari', 'Noto Naskh Arabic', 'Geeza Pro', monospace"; ctx.textAlign = "left"; ctx.direction = "ltr"; ctx.textBaseline = "middle";
    var used = [];
    lab.sort(function (a, b) { return (b[3] - a[3]) || (b[0].f.length - a[0].f.length); });
    lab.forEach(function (a) {
      var p = a[0], q = a[1], r = a[2], t = p.n + (p.f.length > 1 ? " · " + edNum(p.f.length) : ""), tw = ctx.measureText(t).width, x = q[0] + r * 2.2, y = q[1];
      if (x + tw > W - 4) x = q[0] - r * 2.2 - tw;
      var box = [x - 6, y - 11, x + tw + 6, y + 11];
      if (used.some(function (u) { return box[0] < u[2] && box[2] > u[0] && box[1] < u[3] && box[3] > u[1]; })) return;
      used.push(box);
      ctx.fillStyle = "rgba(13,17,22,.8)"; ctx.fillRect(x - 6, y - 11, tw + 12, 22);
      ctx.fillStyle = a[3] ? "#FFD800" : "#E7F0F9"; ctx.fillText(t, x, y + 1);
    });
  }
  function line(f) {
    ctx.beginPath(); var pen = false;
    for (var t = -180; t <= 180; t += 4) {
      var a = f(t), q = proj(a[0], a[1]);
      if (q[2] > 0) { pen ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); pen = true; } else pen = false;
    }
    ctx.stroke();
  }
  function tick() {
    raf = 0;
    if (!drag && !reduce && sel < 0 && Date.now() > idle) lon0 = (lon0 + 0.06) % 360;
    draw(); place();
    if (seen && !document.hidden) raf = requestAnimationFrame(tick);
  }
  function go() { if (!raf && pts.length && !reduce) raf = requestAnimationFrame(tick); }
  function at(e) {
    var r = c.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = -1, bd = 16;
    pins.forEach(function (p, k) {
      if (!p._q || p._q[2] <= .05) return;
      var d = Math.hypot(p._q[0] - x, p._q[1] - y) - rad(p); if (d < bd) { bd = d; best = k; }
    });
    return best;
  }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m]; }); }
  function open(k) {
    sel = k;
    if (k < 0) { card.hidden = true; if (reduce) draw(); return; }
    var p = pins[k], list = p.f.map(function (i) { return films[i]; });
    card.innerHTML = '<button type="button" class="gx" aria-label="' + edT("Close", "বন্ধ করুন") + '">×</button><b>' + esc(p.n) + '</b><span class="mono">' + edT(list.length + (list.length === 1 ? " film" : " films"), edNum(list.length) + "টি ফিল্ম") + "</span><ul>" +
      list.map(function (x) { return '<li><a href="' + esc(x.u) + '">' + esc(x.q) + "</a></li>"; }).join("") + "</ul>";
    card.hidden = false; place(); if (reduce) draw();
  }
  function place() {
    if (sel < 0 || card.hidden) return;
    var q = pins[sel]._q; if (!q || q[2] <= 0.05) { card.style.opacity = ".35"; return; }
    card.style.opacity = "1";
    var cw = card.offsetWidth, ch = card.offsetHeight, bw = box.clientWidth, bh = box.clientHeight;
    var x = Math.max(8, Math.min(bw - cw - 8, q[0] - cw / 2)), y = q[1] + 18;
    if (y + ch > bh - 8) y = Math.max(8, q[1] - ch - 18);
    card.style.left = x + "px"; card.style.top = y + "px";
  }
  card.addEventListener("click", function (e) { if (e.target.classList.contains("gx")) open(-1); });
  c.addEventListener("pointerdown", function (e) { drag = { x: e.clientX, y: e.clientY, lon: lon0, lat: lat0, moved: false }; c.setPointerCapture(e.pointerId); });
  c.addEventListener("pointermove", function (e) {
    if (drag) {
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
      lon0 = drag.lon - dx * 0.35; lat0 = Math.max(-60, Math.min(60, drag.lat + dy * 0.35));
    } else { hover = at(e); c.style.cursor = hover >= 0 ? "pointer" : "grab"; }
    if (reduce) { draw(); place(); }
  });
  c.addEventListener("pointerup", function (e) {
    var moved = drag && drag.moved; drag = null; idle = Date.now() + 4000;
    if (!moved) open(at(e));
  });
  c.addEventListener("pointerleave", function () { hover = -1; });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") open(-1); });
  window.addEventListener("resize", function () { size(); draw(); place(); });
  document.addEventListener("visibilitychange", function () { if (!document.hidden) go(); });
  if ("IntersectionObserver" in window) new IntersectionObserver(function (es) { seen = es[es.length - 1].isIntersecting; if (seen) go(); }).observe(c);
  size(); draw();
  fetch(c.getAttribute("data-src")).then(function (r) { return r.json(); }).then(function (d) {
    pts = d; draw(); go();
  });
})();
