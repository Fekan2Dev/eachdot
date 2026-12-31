/* Each Dot: small helpers. Every page works without this file. */
(function () {
  document.documentElement.classList.add("js");
  // On Bangla pages every line this file writes is Bangla too
  var isBn = document.documentElement.lang === "bn";
  window.edNum = function (x) { return isBn ? String(x).replace(/\d/g, function (d) { return "০১২৩৪৫৬৭৮৯"[d]; }) : String(x); };
  // Hindi and Urdu: the lines come from msg-hi.js / msg-ur.js, keyed by the English one ("{n} found")
  var lang = document.documentElement.lang || "en", MSG = window.ED_MSG, TPL = MSG ? Object.keys(MSG).filter(function (k) { return k.indexOf("{") >= 0; }).map(function (k) {
    return { k: k, r: new RegExp("^" + k.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{n\}|\{total\}/g, "(\\d+)").replace(/\{\w+\}/g, "(.+)") + "$"), n: k.match(/\{\w+\}/g) };
  }) : [];
  window.edT = function (en, bn) {
    if (isBn) return bn;
    if (!MSG) return en;
    if (!en) return bn.replace(/=bn/g, "=" + lang);  // subtitle language of the player
    var s = en.trim(), pre = /^ /.test(en) ? " " : "", i, m;
    if (MSG[s]) return pre + MSG[s];
    for (i = 0; i < TPL.length; i++) if ((m = s.match(TPL[i].r))) return pre + TPL[i].n.reduce(function (o, x, j) { return o.replace(x, m[j + 1]); }, MSG[TPL[i].k]);
    return en;
  };
  // ৭১ and 71 find the same thing
  function plain(t) { return t.normalize("NFC").replace(/[০-৯]/g, function (d) { return "০১২৩৪৫৬৭৮৯".indexOf(d); }).replace(/\u00a0/g, " ").toLowerCase(); }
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
    if (c && n) c.textContent = edT(n + " of " + dots.length + " seen", edNum(dots.length) + "টির মধ্যে " + edNum(n) + "টি দেখা হয়েছে");
  });
  // random film
  document.querySelectorAll("[data-random]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      fetch(a.getAttribute("href").replace(/(bn\/)?films\/?$/, "") + "sitemap.xml").then(function (r) { return r.text(); }).then(function (t) {
        var urls = (t.match(/<loc>[^<]+\/films\/[^<]+<\/loc>/g) || []).map(function (x) { return x.slice(5, -6); }).filter(function (x) { return ((x.match(/\/(bn|hi|ur)\/films\//) || [])[1] || "en") === lang; });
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
      btns.forEach(function (b) {
        var on = b.getAttribute("data-filter") === f;
        b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on));
        // the chosen genre always shows, even when the longer list is closed
        if (b.hasAttribute("data-single")) b.hidden = !on;
        if (b.hasAttribute("data-extra")) b.hidden = !on && !wide;
      });
      cur = f; run();
    }
    var wide = false, more = document.querySelector("[data-more]");
    if (more) more.addEventListener("click", function () {
      wide = !wide; more.setAttribute("aria-expanded", String(wide));
      more.textContent = wide ? edT("Fewer genres", "কম বিষয় দেখান") : edT("+ " + more.getAttribute("data-more") + " more genres", "+ আরও " + edNum(more.getAttribute("data-more")) + "টি বিষয়"); apply(cur);
    });
    var cur = "all", findIn = document.querySelector("[data-find]"), findN = document.querySelector("[data-find-count]");
    function run() {
      var q = findIn ? plain(findIn.value.trim()) : "", n = 0;
      grid.querySelectorAll("[data-topics]").forEach(function (c) {
        var ok = (cur === "all" || (" " + c.getAttribute("data-topics") + " ").indexOf(" " + cur + " ") >= 0) && (!q || plain(c.textContent + " " + c.getAttribute("data-topics").replace(/-/g, " ")).indexOf(q) >= 0);
        c.hidden = !ok; if (ok) n++;
      });
      if (findN) findN.textContent = q || cur !== "all" ? edT(n + " found", edNum(n) + "টি ফিল্ম পাওয়া গেছে") : "";
    }
    if (findIn) findIn.addEventListener("input", run);
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-filter"); apply(f);
        history.replaceState(null, "", f === "all" ? location.pathname : "#" + f);
      });
    });
    var h = location.hash.slice(1);
    if (h && /^[a-z0-9-]{1,60}$/.test(h) && (document.querySelector('[data-filter="' + h + '"]') || grid.querySelector('[data-topics~="' + h + '"]'))) apply(h);
  }
  // Film pages: the cover shows first, then YouTube's player takes its place when it scrolls into view, so search
  // engines can see the video. A press on the cover before that starts the film. Data saver keeps the cover.
  document.querySelectorAll(".video.lite").forEach(function (v) {
    var id = v.getAttribute("data-yt"), t = parseInt((location.search.match(/[?&]t=(\d{1,5})/) || [])[1] || 0, 10), counted = false;
    function count() { if (!counted && window.edCount) { counted = true; window.edCount("play-" + id); } }
    function player(auto) {
      if (!v.classList.contains("lite")) return;
      var f = document.createElement("iframe");
      f.src = "https://www.youtube-nocookie.com/embed/" + id + "?rel=0&playsinline=1&enablejsapi=1&origin=" + encodeURIComponent(location.origin) + (auto ? "&autoplay=1" : "") + (t ? "&start=" + t : "") + (v.getAttribute("data-params") || "");
      f.title = v.getAttribute("data-title"); f.width = 1280; f.height = 720;
      f.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen"; f.allowFullscreen = true;
      f.addEventListener("load", function () { f.contentWindow.postMessage('{"event":"listening","id":1,"channel":"widget"}', "https://www.youtube-nocookie.com"); });
      window.addEventListener("message", function (e) {
        if (e.source !== f.contentWindow || typeof e.data !== "string") return;
        try { var d = JSON.parse(e.data); if (d.info === 1 || (d.info && d.info.playerState === 1)) count(); } catch (x) {}
      });
      v.innerHTML = ""; v.appendChild(f); v.classList.remove("lite");
    }
    v.querySelector(".lite-play").addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); count(); player(true); });
    if (navigator.connection && navigator.connection.saveData) return;
    function later() {
      setTimeout(function () {
        if (!("IntersectionObserver" in window)) return;
        var io = new IntersectionObserver(function (es) { if (es.some(function (x) { return x.isIntersecting; })) { io.disconnect(); player(false); } }, { threshold: 0.1 });
        io.observe(v);
      }, 1500);
    }
    if (document.readyState === "complete") later(); else window.addEventListener("load", later);
  });
  // copy citation
  document.querySelectorAll("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var t = document.getElementById(b.getAttribute("data-copy")).textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
        b.textContent = edT("Copied", "কপি হয়েছে"); setTimeout(function () { b.textContent = edT("Copy", "কপি করুন"); }, 1800);
      }, function () {});
    });
  });
  // share: copy link
  document.querySelectorAll("[data-share]").forEach(function (b) {
    b.addEventListener("click", function () {
      var u = b.getAttribute("data-share");
      if (navigator.share && matchMedia("(pointer:coarse)").matches) { navigator.share({ url: u, title: document.title }).catch(function () {}); return; }
      (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(function () {
        b.textContent = edT("Link copied", "লিংক কপি হয়েছে"); setTimeout(function () { b.textContent = edT("Copy link", "লিংক কপি করুন"); }, 1800);
      }, function () {});
    });
  });
  // reveal on scroll
  var rv = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }); }, { rootMargin: "0px 0px -8% 0px" });
    rv.forEach(function (el) { io.observe(el); });
  } else rv.forEach(function (el) { el.classList.add("in"); });
  // reading bar on film pages, spotlight on hero
  var bar = document.querySelector(".read-bar");
  if (bar && film) addEventListener("scroll", function () {
    var h = document.documentElement; bar.style.width = (100 * h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)) + "%";
  }, { passive: true });
  var spot = document.querySelector("[data-spot]");
  if (spot) spot.addEventListener("pointermove", function (e) {
    var r = spot.getBoundingClientRect(); spot.style.setProperty("--mx", (e.clientX - r.left) + "px"); spot.style.setProperty("--my", (e.clientY - r.top) + "px");
  });
  // search dialog (press / or the Search button)
  var idx = [];
  try { idx = JSON.parse((document.getElementById("ed-index") || {}).textContent || "[]"); } catch (e) {}
  var sd = document.createElement("div"); sd.className = "sd"; sd.setAttribute("role", "dialog"); sd.setAttribute("aria-label", edT("Search films", "ফিল্ম খুঁজুন"));
  sd.innerHTML = '<div class="sd-box"><input type="search" placeholder="' + edT("Search films: flag, empires, Dhaka…", "ফিল্ম খুঁজুন: পতাকা, সাম্রাজ্য, ঢাকা…") + '" aria-label="' + edT("Search films", "ফিল্ম খুঁজুন") + '"><ul class="sd-list"></ul></div>';
  document.body.appendChild(sd);
  var si = sd.querySelector("input"), sl = sd.querySelector(".sd-list"), sel = 0;
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function draw() {
    var q = plain(si.value.trim());
    var r = idx.filter(function (x) { return !q || plain(x.q + " " + x.k + " " + x.t + " " + x.f).indexOf(q) >= 0; }).slice().reverse();
    sel = Math.min(sel, Math.max(0, r.length - 1));
    sl.innerHTML = r.length ? r.map(function (x, i) { return '<li><a href="' + esc(x.u) + '"' + (i === sel ? ' class="on"' : "") + '><span class="mono">#' + edNum((x.n < 10 ? "0" : "") + x.n) + "</span>" + esc(x.q) + "<small>" + esc(x.t) + "</small></a></li>"; }).join("") : '<li class="sd-empty">' + edT("No film yet. Tell us what to explain next on YouTube.", "এ বিষয়ে এখনো কোনো ফিল্ম নেই। কোন বিষয়ে ফিল্ম দেখতে চান, YouTube-এ আমাদের জানান।") + "</li>";
  }
  function open() { sd.classList.add("open"); si.value = ""; sel = 0; draw(); setTimeout(function () { si.focus(); }, 10); }
  function close() { sd.classList.remove("open"); }
  document.querySelectorAll("[data-search]").forEach(function (b) { b.addEventListener("click", open); });
  sd.addEventListener("click", function (e) { if (e.target === sd) close(); });
  si.addEventListener("input", function () { sel = 0; draw(); });
  addEventListener("keydown", function (e) {
    var t = e.target.tagName;
    if (e.key === "/" && !sd.classList.contains("open") && t !== "INPUT" && t !== "TEXTAREA") { e.preventDefault(); open(); return; }
    if (!sd.classList.contains("open")) return;
    var links = sl.querySelectorAll("a");
    if (e.key === "Escape") close();
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + links.length) % Math.max(1, links.length); draw(); }
    else if (e.key === "Enter" && links[sel]) location.href = links[sel].href;
  });
  // Language menu: closes on a press outside or Escape
  var lm = document.querySelector(".lang-menu");
  if (lm) {
    document.addEventListener("click", function (e) { if (lm.open && !lm.contains(e.target)) lm.open = false; });
    addEventListener("keydown", function (e) { if (e.key === "Escape" && lm.open) { lm.open = false; lm.querySelector("summary").focus(); } });
  }
  // Shorts arrows
  var sh = document.querySelector("[data-shorts]");
  if (sh) {
    var arrs = document.querySelectorAll("[data-scroll]"), way = document.documentElement.dir === "rtl" ? -1 : 1;
    function upd() { arrs.forEach(function (b) { var d = +b.getAttribute("data-scroll"); var at = sh.scrollLeft * way; b.disabled = d < 0 ? at < 4 : at + sh.clientWidth > sh.scrollWidth - 4; }); }
    arrs.forEach(function (b) { b.addEventListener("click", function () { sh.scrollBy({ left: way * b.getAttribute("data-scroll") * sh.clientWidth * 0.84, behavior: "smooth" }); }); });
    sh.addEventListener("scroll", upd, { passive: true }); addEventListener("resize", upd); upd();
  }
  // 3D lab: a still picture first; the viewer and three.js (about 1.3 MB) load only when someone taps
  var lab = document.querySelector("[data-lab]");
  if (lab) {
    var stage = lab.querySelector(".lab-stage"), viewer = null, sel = { item: null, v: {} };
    var seg = lab.querySelector("[data-seg]"), nameEl = lab.querySelector("[data-lab-name]"), capEl = lab.querySelector("[data-lab-cap]"), status = lab.querySelector(".lab-status");
    var items = lab.querySelectorAll(".lab-list [data-model]");
    function vars(btn) { return JSON.parse(btn.getAttribute("data-variants")); }
    function pick(btn, vi) {
      var key = btn.getAttribute("data-model"), vs = vars(btn);
      if (vi == null) vi = sel.v[key] || 0; sel.item = btn; sel.v[key] = vi;
      items.forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
      nameEl.textContent = btn.getAttribute("data-name"); capEl.textContent = vs[vi].cap || "";
      seg.hidden = vs.length < 2; seg.innerHTML = "";
      if (vs.length > 1) vs.forEach(function (v, i) {
        var b = document.createElement("button"); b.type = "button"; b.textContent = v.label; b.setAttribute("aria-pressed", String(i === vi));
        b.addEventListener("click", function () { pick(btn, i); }); seg.appendChild(b);
      });
      if (viewer) viewer.show(vs[vi].view);
    }
    items.forEach(function (b) { b.addEventListener("click", function () { pick(b); }); });
    pick(items[0], 0);
    var gl = false; try { gl = !!document.createElement("canvas").getContext("webgl2"); } catch (e) {}
    var go = lab.querySelector("[data-lab-go]"), loading = false;
    function load() {
      if (viewer || loading || !gl) return; loading = true;
      lab.classList.add("starting"); status.textContent = edT("Loading 3D…", "থ্রিডি মডেল লোড হচ্ছে…");
      import(stage.getAttribute("data-viewer")).then(function (m) { viewer = m.mount(stage); lab.classList.add("ready"); pick(sel.item); },
        function () { loading = false; lab.classList.remove("starting"); status.textContent = edT("The 3D viewer could not load.", "থ্রিডি মডেলটি লোড করা যায়নি।"); });
    }
    if (!gl) { if (go) go.hidden = true; status.textContent = edT("3D needs a browser with WebGL.", "থ্রিডি মডেল দেখতে WebGL-সমর্থিত ব্রাউজার প্রয়োজন।"); }
    if (go) go.addEventListener("click", load);
    items.forEach(function (b) { b.addEventListener("click", load); });
    seg.addEventListener("click", load);
  }
})();
// Every YouTube video link plays here, in an overlay or the page's own player. Visitors never leave the site.
(function () {
  function parse(href) {
    var m = href.match(/(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/)|youtu\.be\/)([\w-]{11})/);
    if (!m) return null;
    var t = href.match(/[?&](?:t|start)=(\d+)/);
    return { id: m[1], t: t ? +t[1] : 0, short: /\/shorts\//.test(href) };
  }
  function frame(id, t, title) {
    var f = document.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0&playsinline=1" + (t ? "&start=" + t : "") + edT("", "&hl=bn&cc_lang_pref=bn&cc_load_policy=1");
    if (window.edCount) window.edCount("play-" + id);
    f.title = title || "Each Dot film"; f.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen"; f.allowFullscreen = true;
    return f;
  }
  var modal;
  function overlay(v, title) {
    if (!modal) {
      modal = document.createElement("dialog"); modal.className = "yt-modal";
      modal.innerHTML = '<button class="yt-x" type="button" aria-label="' + edT("Close video", "ভিডিও বন্ধ করুন") + '">×</button><div class="yt-box"></div>';
      document.body.appendChild(modal);
      modal.querySelector(".yt-x").addEventListener("click", function () { modal.close(); });
      modal.addEventListener("click", function (e) { if (e.target === modal) modal.close(); });
      modal.addEventListener("close", function () { modal.querySelector(".yt-box").innerHTML = ""; });
    }
    var box = modal.querySelector(".yt-box");
    box.className = "yt-box" + (v.short ? " short" : "");
    box.innerHTML = ""; box.appendChild(frame(v.id, v.t, title)); modal.showModal();
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || a.hasAttribute("data-external") || e.metaKey || e.ctrlKey || e.shiftKey) return;
    var v = parse(a.href);
    if (!v) return;
    e.preventDefault();
    // A chapter link on the film's own page plays in that page's player, from that moment.
    var own = document.querySelector('.video[data-yt="' + v.id + '"]');
    if (own && !v.short) {
      own.innerHTML = ""; own.classList.remove("lite"); own.appendChild(frame(v.id, v.t, own.getAttribute("data-title")));
      own.scrollIntoView({ behavior: "smooth", block: "center" }); return;
    }
    overlay(v, a.getAttribute("aria-label") || a.textContent.trim());
  });
})();

/* Release tags: Coming soon, then Out now for 2 days, New until day 7, then no tag. */
(function () {
  var tags = document.querySelectorAll("[data-tag]");
  function run() {
    tags.forEach(function (t) {
      var age = (Date.now() - Date.parse(t.getAttribute("data-at"))) / 864e5, soon = t.hasAttribute("data-held") || age < 0.0007;
      t.textContent = soon ? edT("Coming soon", "শিগগিরই আসছে") : age < 2 ? edT("Out now", "এখন দেখুন") : edT("New", "নতুন");
      t.hidden = !soon && age >= 7;
    });
  }
  if (tags.length) { run(); setInterval(run, 30000); }
})();

/* Coming-soon cards: tap one to see when it comes out. Once the time passes, the card plays the video. */
(function () {
  var cards = document.querySelectorAll("[data-soon]");
  if (!cards.length) return;
  var dlg;
  function out(c) { return !c.hasAttribute("data-held") && Date.now() >= Date.parse(c.getAttribute("data-at")) + 60000; }
  function refresh() {
    cards.forEach(function (c) {
      if (out(c)) c.querySelector("[data-when]").textContent = edT("Tap to watch", "দেখতে ক্লিক করুন");
    });
  }
  function left(ms) {
    var m = Math.max(1, Math.round(ms / 60000)), d = Math.floor(m / 1440), h = Math.floor(m % 1440 / 60);
    function n(x, w) { return edT(x + " " + w + (x === 1 ? "" : "s"), edNum(x) + " " + { day: "দিন", hour: "ঘণ্টা", minute: "মিনিট" }[w]); }
    return d ? n(d, "day") + (h ? " " + n(h, "hour") : "") : h ? n(h, "hour") + (m % 60 ? " " + n(m % 60, "minute") : "") : n(m, "minute");
  }
  function open(c) {
    if (!dlg) {
      dlg = document.createElement("dialog"); dlg.className = "soon-dlg"; dlg.setAttribute("aria-labelledby", "soon-h");
      dlg.innerHTML = '<img alt=""><div class="in"><h3 id="soon-h"></h3><p class="big"></p><p class="loc"></p><p class="blurb"></p><div class="actions"><a class="btn y" data-external target="_blank" rel="noopener" href="https://www.youtube.com/@EachDot?sub_confirmation=1">' + edT("Subscribe on YouTube", "YouTube-এ সাবস্ক্রাইব করুন") + '</a><button class="btn" type="button">' + edT("Close", "বন্ধ করুন") + '</button></div></div>';
      document.body.appendChild(dlg);
      dlg.querySelector("button").addEventListener("click", function () { dlg.close(); });
      dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    }
    var at = new Date(c.getAttribute("data-at"));
    dlg.className = "soon-dlg" + (c.classList.contains("tall") ? " tall" : "");
    dlg.querySelector("img").src = c.querySelector("img").src;
    dlg.querySelector("h3").textContent = c.getAttribute("data-title");
    dlg.querySelector(".big").textContent = c.hasAttribute("data-held") ? edT("Coming very soon", "খুব শিগগিরই আসছে") : edT("Comes out in " + left(at - Date.now()), left(at - Date.now()) + " পর প্রকাশিত হবে");
    var local = at.toLocaleString(edT("en-GB", "bn-BD"), { weekday: "long", day: "numeric", month: "long", hour: "numeric", minute: "2-digit", hour12: true });
    dlg.querySelector(".loc").hidden = c.hasAttribute("data-held");
    dlg.querySelector(".loc").textContent = local + (at.getTimezoneOffset() === -360 ? "" : edT(" your time", " (আপনার সময়)"));
    dlg.querySelector(".blurb").textContent = c.getAttribute("data-blurb");
    dlg.showModal();
  }
  cards.forEach(function (c) {
    c.addEventListener("click", function () {
      if (!out(c)) return open(c);
      var a = document.createElement("a"); a.href = c.getAttribute("data-href"); a.setAttribute("aria-label", c.getAttribute("data-title"));
      a.hidden = true; document.body.appendChild(a); a.click(); a.remove();
    });
  });
  refresh(); setInterval(refresh, 30000);
})();

/* Home: silent scenes from The Journey of a Dot behind the headline. They stop off screen, and stay off for data saver or reduced motion. */
(function () {
  var v = document.querySelector("[data-hero]"), b = document.querySelector("[data-hero-toggle]");
  if (!v || !b) return;
  var still = (navigator.connection && navigator.connection.saveData) || matchMedia("(prefers-reduced-motion:reduce)").matches, stopped = still, seen = true;
  function icon() {
    b.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="' + (stopped ? "M8 5v14l11-7z" : "M7 5h4v14H7zM13 5h4v14h-4z") + '"/></svg>';
    b.setAttribute("aria-label", stopped ? edT("Play the background scenes", "পেছনের দৃশ্য চালান") : edT("Pause the background scenes", "পেছনের দৃশ্য থামান"));
  }
  function go() {
    if (stopped || !seen) { v.pause(); return; }
    if (!v.src) v.src = v.getAttribute(matchMedia("(max-width:640px)").matches ? "data-tall" : "data-wide");
    var p = v.play();
    if (p) p.catch(function () { stopped = true; icon(); });
  }
  v.muted = true;
  v.addEventListener("playing", function () { v.classList.add("on"); });
  b.addEventListener("click", function () { stopped = !stopped; icon(); go(); });
  b.hidden = false; icon();
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; go(); }).observe(v);
  else go();
})();
