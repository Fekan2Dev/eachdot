/* Each Dot globe: Natural Earth land as dots on a sphere, film places as yellow pins.
   Drag to turn. Pins link to their film. Text content lives in the HTML list beside it. */
(function () {
  var c = document.querySelector("canvas.globe");
  if (!c || !c.getContext) return;
  var ctx = c.getContext("2d");
  var pins = JSON.parse(c.getAttribute("data-pins") || "[]");
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var D = Math.PI / 180, pts = [], lon0 = 88, lat0 = 20, drag = null, hover = -1, raf = 0, idle = 0, W = 0, R = 0;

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
  function draw() {
    ctx.clearRect(0, 0, W, W);
    var g = ctx.createRadialGradient(W / 2 - R * .35, W / 2 - R * .4, R * .1, W / 2, W / 2, R);
    g.addColorStop(0, "#16294A"); g.addColorStop(1, "#0B1424");
    ctx.beginPath(); ctx.arc(W / 2, W / 2, R, 0, 7); ctx.fillStyle = g; ctx.fill();
    ctx.lineWidth = 1; ctx.strokeStyle = "rgba(231,240,249,.18)"; ctx.stroke();
    // graticule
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
    ctx.font = "500 " + Math.max(11, W / 42) + "px 'IBM Plex Mono', monospace";
    ctx.textBaseline = "middle";
    pins.forEach(function (p, k) {
      var q = proj(p.lat, p.lon); p._q = q;
      if (q[2] <= 0.05) return;
      var on = k === hover, r = (on ? 7 : 5.5) * (W / 520 + .4);
      ctx.beginPath(); ctx.arc(q[0], q[1], r * 1.9, 0, 7);
      ctx.strokeStyle = "rgba(231,240,249," + (0.5 + .5 * q[2]) + ")"; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.beginPath(); ctx.arc(q[0], q[1], r, 0, 7); ctx.fillStyle = "#FFD800"; ctx.fill();
      if (q[2] > 0.35) {
        var t = p.label, tw = ctx.measureText(t).width, x = q[0] + r * 2.6, y = q[1];
        if (x + tw > W - 4) x = q[0] - r * 2.6 - tw;
        ctx.fillStyle = "rgba(13,17,22,.78)"; ctx.fillRect(x - 6, y - 11, tw + 12, 22);
        ctx.fillStyle = on ? "#FFD800" : "#E7F0F9"; ctx.fillText(t, x, y + 1);
      }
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
    if (!drag && !reduce && Date.now() > idle) lon0 = (lon0 + 0.06) % 360;
    draw(); raf = requestAnimationFrame(tick);
  }
  function at(e) {
    var r = c.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = -1, bd = 22;
    pins.forEach(function (p, k) {
      if (!p._q || p._q[2] <= .05) return;
      var d = Math.hypot(p._q[0] - x, p._q[1] - y); if (d < bd) { bd = d; best = k; }
    });
    return best;
  }
  c.addEventListener("pointerdown", function (e) { drag = { x: e.clientX, y: e.clientY, lon: lon0, lat: lat0, moved: false }; c.setPointerCapture(e.pointerId); });
  c.addEventListener("pointermove", function (e) {
    if (drag) {
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
      lon0 = drag.lon - dx * 0.35; lat0 = Math.max(-60, Math.min(60, drag.lat + dy * 0.35));
    } else { hover = at(e); c.style.cursor = hover >= 0 ? "pointer" : "grab"; }
    if (reduce) draw();
  });
  c.addEventListener("pointerup", function (e) {
    var moved = drag && drag.moved; drag = null; idle = Date.now() + 4000;
    if (!moved) { var k = at(e); if (k >= 0) location.href = pins[k].url; }
  });
  c.addEventListener("pointerleave", function () { hover = -1; });
  window.addEventListener("resize", function () { size(); draw(); });
  document.addEventListener("visibilitychange", function () { if (document.hidden) cancelAnimationFrame(raf); else tick(); });
  size(); draw();
  fetch(c.getAttribute("data-src")).then(function (r) { return r.json(); }).then(function (d) {
    pts = d; if (reduce) draw(); else tick();
  });
})();
