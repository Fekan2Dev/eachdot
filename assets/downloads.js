// Each Dot carousel downloads: one email, the file starts at once, and next time no form.
// Remembers "joined" in this browser only (localStorage, no cookie, nothing sent anywhere).
(() => {
  const KEY = "eachdot-joined";
  const sheet = document.getElementById("dl-sheet");
  const form = document.getElementById("dl-form");
  if (!sheet || !form) return;
  const $ = (id) => document.getElementById(id);
  const joined = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } };
  let pending = [];

  function fetchFile(url) {
    const a = document.createElement("a");
    a.href = url; a.download = ""; document.body.appendChild(a); a.click(); a.remove();
  }
  function toast(msg) {
    let t = $("dl-toast");
    if (!t) { t = document.createElement("div"); t.id = "dl-toast"; t.className = "dl-toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = msg; t.classList.add("on"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("on"), 3200);
  }
  function listFor(urls) {
    const box = $("dl-list"); box.innerHTML = "";
    if (urls.length < 2) return;
    urls.forEach((u) => { const a = document.createElement("a"); a.className = "btn sm"; a.href = u; a.download = ""; a.textContent = decodeURIComponent(u.split("/").pop()).replace(/-/g, " ").replace(/\.pdf$/, ""); box.appendChild(a); });
  }
  function open(urls, title, cover) {
    pending = urls;
    if (joined()) {
      if (urls.length === 1) { fetchFile(urls[0]); toast(edT("Downloading " + title, "ডাউনলোড হচ্ছে: " + title)); return; }
      $("dl-name").textContent = title; listFor(urls); show(2); sheet.showModal(); return;
    }
    $("dl-cover").src = cover || ""; $("dl-cover").hidden = !cover;
    $("dl-name").textContent = title; show(1); sheet.showModal();
    setTimeout(() => $("dl-email").focus(), 50);
  }
  function show(step) {
    form.querySelector(".dl-step1").hidden = step !== 1;
    form.querySelector(".dl-step2").hidden = step !== 2;
  }

  document.querySelectorAll(".dl-get").forEach((b) => b.addEventListener("click", (e) => {
    e.preventDefault(); open([b.dataset.pdf], b.dataset.title, b.dataset.cover);
  }));

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const email = $("dl-email");
    if (!email.checkValidity()) { email.reportValidity(); return; }
    // Sign up in the background; the reply can't be read (no-cors), so the file starts either way.
    fetch(form.action, { method: "POST", mode: "no-cors", body: new URLSearchParams({ email_address: email.value.trim() }) }).catch(() => {});
    try { localStorage.setItem(KEY, "1"); } catch {}
    if (pending.length === 1) fetchFile(pending[0]);
    listFor(pending); show(2);
  });
  // Signed up before on another phone or browser: no need to type the email again.
  $("dl-skip").addEventListener("click", () => {
    try { localStorage.setItem(KEY, "1"); } catch {}
    if (pending.length === 1) fetchFile(pending[0]);
    listFor(pending); show(2);
  });
  $("dl-x").addEventListener("click", () => sheet.close());
  sheet.addEventListener("click", (e) => { if (e.target === sheet) sheet.close(); });

  // Arriving from a link like /carousels/#taka: bring that card into view and mark it.
  const hit = location.hash && document.getElementById(location.hash.slice(1));
  if (hit && hit.classList.contains("dl-card")) { hit.classList.add("hit"); hit.scrollIntoView({ block: "center" }); }
})();
