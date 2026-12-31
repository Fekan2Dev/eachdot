"""Every page of eachdot.org except the film pages, in Bangla. build_pages.py runs this last.
It reads each finished English page, swaps every piece of text for its Bangla (site_1-3.txt, content_bn.py) and points
every link at the Bangla side, so the two never drift apart. Text with no Bangla stays English and is listed as MISSING."""
import re, json, html, unicodedata, hashlib, importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent; WEB = HERE.parents[1]
sp = importlib.util.spec_from_file_location("bb", HERE / "build_bn.py"); bb = importlib.util.module_from_spec(sp); sp.loader.exec_module(bb)
bp, SITE, C, P = bb.bp, bb.bp.SITE, bb.C, bb.cb.P
PAGES = ["", "films/", "facts/", "carousels/", "library/", "method/", "about/", "press/", "pack/thanks/"] + [f"pack/{p.name}/" for p in (WEB / "pack").iterdir() if p.is_dir() and p.name != "thanks" and (p / "index.html").exists()] + [f"topics/{t['slug']}/" for t in json.loads((WEB / "tools/topics.json").read_text())]
FILES = ["privacy.html", "terms.html", "data-deletion.html", "404.html"]; HAND = FILES[:3]  # HAND: written by hand, relative links
FILMS = [f"films/{s}/" for s in P if (WEB / f"bn/films/{s}/index.html").exists()]
HAS = set(PAGES + FILES + FILMS)
norm = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFC", html.unescape(s).replace("\u00a0", " "))).strip()
T = {}
def put(en, b, cur=""):
    bb.CUR = cur; T.setdefault(norm(en), html.unescape(bb.bn(b)))
for f in ("site_1.txt", "site_2.txt", "site_3.txt"):
    for n, l in enumerate((HERE / f).read_text(encoding="utf-8").splitlines(), 1):
        if l.strip() and not l.startswith("# "):
            a, eq, b = l.partition(" => "); assert eq, f"{f}:{n}: {l}"; put(a, b)
SENT = lambda s: re.split(r"(?<=[.?!]) (?=[A-Z0-9])", s); BSENT = lambda s: re.split(r"(?<=[।?!]) ", s)
ANS, PAIR = [], {}
for s, p in P.items():
    if s not in C: continue
    e = C[s]; put(e["question"], p["q"], s); ANS.append((norm(e["answer"]), [html.unescape(bb.bn(x)) for x in BSENT(p["a"])], s))
    for (v, l), (bv, bl) in zip([(x["value"], x["label"]) if isinstance(x, dict) else x for x in e["facts"]], p["f"]):
        bb.CUR = s; PAIR[(norm(v), norm(l))] = (html.unescape(bb.bn(bv)), html.unescape(bb.bn(bl)))
    for x, (bq, _) in zip(e.get("qa") or e.get("faq") or [], p["qa"] or []): put(x["q"] if isinstance(x, dict) else x[0], bq, s)
bb.CUR = ""
MON = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split()))
MONRX = "(" + "|".join(MON) + ")[a-z]*"
NUMRX = re.compile(r"\d[\d,]*(?:\.\d+)?"); SHAPE = {}
for k, v in T.items():
    if NUMRX.search(k): SHAPE.setdefault(NUMRX.sub("#", k), (NUMRX.findall(k), v))
NAMES = {"Each Dot", "WhatsApp", "Facebook", "YouTube", "Instagram", "TikTok", "LinkedIn", "English", "eachdotmedia@gmail.com", "GoatCounter", "Kit", "Each Dot Tools", "Meta Platform Terms", "TikTok Developer Terms", "LinkedIn API Terms", "Google API Services User Data Policy", "you@example.com", "myaccount.google.com/permissions"}
MISSING = {}
short = lambda x: f"{x:.2f}".rstrip("0").rstrip(".")
def tr(s, page=""):
    """One piece of text, or None when we have no Bangla for it."""
    k = norm(s)
    if not re.search("[A-Za-z]", k): return bb.dig(k)
    if k in T: return T[k]
    if k in NAMES: return k
    if m := re.fullmatch(r"([\d.]+)([KM]) views|([\d.]+)([KM])", k):
        n = float(m[1] or m[3]) * (1e3 if (m[2] or m[4]) == "K" else 1e6)
        t = f"{short(n / 1e7)} কোটি" if n >= 1e7 else f"{short(n / 1e5)} লাখ" if n >= 1e5 else f"{short(n / 1e3)} হাজার"
        return bb.dig(t) + (" ভিউ" if m[1] else "")
    if m := re.fullmatch(r"(?:(\d+) )?" + MONRX + r" (\d{4})", k): return bb.dig(" ".join(x for x in (m[1], MON[m[2]], m[3]) if x))
    if m := re.fullmatch(r"(\d+) films?", k): return bb.dig(m[1] + "টি ফিল্ম")
    if m := re.fullmatch(r"Slide (\d+) of (\d+): (.+)", k): return bb.dig(f"স্লাইড {m[1]}, মোট {m[2]}: ") + (tr(m[3], page) or m[3])
    if m := re.fullmatch(r"Cover of the carousel: (.+)", k): return "ক্যারোসেলের কভার: " + (tr(m[1], page) or m[1])
    if m := re.fullmatch(r"Download PDF · ([\d.]+ MB)", k): return "PDF ডাউনলোড · " + bb.dig(m[1].split()[0]) + " MB"
    if m := re.fullmatch(r"([\d.]+) MB", k): return bb.dig(m[1]) + " MB"
    if m := re.fullmatch(r"© (\d+) Each Dot", k): return "© " + bb.dig(m[1]) + " Each Dot"
    if k == "PDF": return k
    if " · " in k:
        parts = [tr(x, page) for x in k.split(" · ")]
        if all(parts): return " · ".join(parts)
    if k.startswith("/ ") and (x := tr(k[2:], page)): return "/ " + x
    if k.endswith(" →") and (x := T.get(k[:-2])): return x + " →"
    for en, b, slug in ANS:  # a card shows the start of a film's short answer: take the same share of the Bangla one
        cutoff = k.endswith("…"); body = k.rstrip("…").strip()
        if len(body) > 25 and en.startswith(body):
            if body == en: return " ".join(b)
            es, tot, out = SENT(en), 0, []
            n = 0
            for x in es:
                tot += len(x) + 1
                if tot - 1 <= len(body) + 1: n += 1
            limit = max(len(b[0]), len(" ".join(b)) * len(body) / len(en) * 1.08); used = 0
            for x in b[:max(1, n + 1)]:
                if out and used + len(x) > limit: break
                out.append(x); used += len(x) + 1
            return " ".join(out)
    if (h := SHAPE.get(NUMRX.sub("#", k))):
        now, v = NUMRX.findall(k), h[1]
        swap = {bb.dig(a): bb.dig(b) for a, b in zip(h[0], now) if a != b}
        return re.sub(r"[০-৯][০-৯,]*(?:\.[০-৯]+)?", lambda m: swap.get(m[0], m[0]), v)
    return None
def text(raw, page, attr=False, quiet=False):
    if not norm(raw): return raw
    t = tr(raw, page)
    if t is None:
        if not quiet and re.search("[A-Za-z]{3,}", html.unescape(raw)): MISSING.setdefault(norm(raw), page)
        return raw
    a, b = re.match(r"\s*", raw)[0], re.search(r"\s*$", raw)[0]
    if t[0] in "।," or t.startswith(("টা ", "টি ")): a = ""
    return a + html.escape(t.replace("U+০৯F৩", "U+09F3"), quote=attr) + b
def link(u, hand=False):
    """An address on this site moves to its Bangla page when there is one."""
    m = re.match(re.escape(SITE) + r"([^?#]*)(.*)$", u)
    return f"{SITE}bn/{m[1]}{m[2]}" if m and m[1] in HAS else u
GLOBE = json.loads((HERE / "countries_bn.json").read_text())
def pins(m):
    d = json.loads(html.unescape(m[1]))
    for f in d["f"]: f["q"] = tr(f["q"], "globe") or f["q"]; f["u"] = link(f["u"])
    for c in d["c"]:
        if c["n"] in GLOBE: c["n"] = GLOBE[c["n"]]
        else: MISSING[c["n"]] = "globe"
    return f"data-pins='{html.escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')))}'"
def variants(m):
    d = json.loads(html.unescape(m[1]))
    for v in d:
        for k in ("label", "cap"):
            if v.get(k): v[k] = tr(v[k], "3D") or (MISSING.setdefault(v[k], "3D"), v[k])[1]
    return "data-variants='" + html.escape(json.dumps(d, ensure_ascii=False)) + "'"
ATTR = re.compile(r'\s(alt|title|aria-label|placeholder|data-name|data-title|data-blurb)="([^"]*[A-Za-z][^"]*)"')
def tag(t, page):
    t = re.sub(r"data-pins='([^']*)'", pins, t); t = re.sub(r"data-variants='([^']*)'", variants, t)
    t = ATTR.sub(lambda m: f' {m[1]}="{text(m[2], page, True)}"', t)
    if t.startswith("<a "): t = re.sub(r'href="([^"]*)"', lambda m: f'href="{link(m[1])}"', t)
    return t
def body(h, page):
    h = re.sub(r"(<b>)([^<]+)(</b>\s*<span>)([^<]+)(</span>)", lambda m: (lambda r: m[1] + html.escape(r[0]) + m[3] + html.escape(r[1]) + m[5] if r else m[0])(PAIR.get((norm(m[2]), norm(m[4])))), h)
    out, skip = [], None
    for x in re.split(r"(<!--.*?-->|<[^>]+>)", h, flags=re.S):
        if skip:
            out.append(x)
            if x == f"</{skip}>": skip = None
        elif x.startswith("<"):
            if m := re.match(r"<(script|style|svg)\b", x): skip = m[1]; out.append(x)
            else: out.append(tag(x, page))
        elif x.strip() == "." and out and out[-1].startswith("</"): out.append(x.replace(".", "।"))
        else: out.append(text(x, page, quiet=len(out) > 0 and out[-1].startswith('<a href="http') and SITE not in out[-1]))  # names of sources stay English
    return "".join(out)
EN_N = {x["u"].rstrip("/").split("/")[-1]: x["n"] for x in json.loads(re.search(r'id="ed-index">(.*?)</script>', (WEB / "index.html").read_text(encoding="utf-8"), re.S)[1])}  # same film numbers as the English search
INDEX = json.dumps([{**x, "n": EN_N[x["u"].rstrip("/").split("/")[-1]], "t": " · ".join(tr(g) or g for g in C[x["u"].rstrip("/").split("/")[-1]].get("genres", []))} for x in sorted(json.loads(bp.SEARCH_INDEX), key=lambda x: EN_N[x["u"].rstrip("/").split("/")[-1]])], ensure_ascii=False).replace("</", "<\\/")
IDX = lambda h: re.sub(r'(<script type="application/json" id="ed-index">).*?(</script>)', lambda m: m[1] + INDEX + m[2], h, flags=re.S)
def build(path):
    src = (WEB / path / "index.html" if path == "" or path.endswith("/") else WEB / path); h = unicodedata.normalize("NFC", src.read_text(encoding="utf-8")); en, me = SITE + path, SITE + "bn/" + path
    hd, sep, bd = h.partition("<body"); bd = sep + bd; title = norm(re.search(r"<title>(.*?)</title>", hd, re.S)[1]); bt = tr(title, path) or (MISSING.setdefault(title, path), title)[1]
    hd = re.sub(r'(<script src="[^"]*lang\.js(?:\?v=\w+)?")(?: data-\w+="[^"]*")+', r"\1", hd)
    if path in HAND:
        hd = hd.replace(re.search(r"<title>.*?</title>", hd)[0], f"<title>{html.escape(bt)}</title>").replace('href="assets/', 'href="../assets/').replace('src="assets/lang.js"', 'src="../assets/lang.js"')
        a, s2, b = bd.partition('<p class="muted">') if '<p class="muted">' in bd else bd.partition("</h1>")
        bd = body(bd, path).replace('src="assets/', 'src="../assets/').replace('<a href="bn/' + path + '" lang="bn" hreflang="bn">বাংলা</a>', f'<a href="../{path}" lang="en" hreflang="en">English</a>').replace('href="hi/', 'href="../hi/').replace('href="ur/', 'href="../ur/')
        bd = bd.replace("</h1>", '</h1>\n<p class="muted">এটি পাঠকের সুবিধার জন্য দেওয়া বাংলা অনুবাদ। দুই ভাষায় অমিল থাকলে <a href="../' + path + '" lang="en" hreflang="en">ইংরেজি পেজটিই</a> প্রযোজ্য হবে।</p>', 1)
    else:
        desc = norm(re.search(r'<meta name="description" content="([^"]*)"', hd)[1])
        bdesc = T.get(desc) or tr(desc, path) or DESC.get(path)
        if not bdesc: MISSING.setdefault(desc, path + " (description)"); bdesc = desc
        for k, v in (("description", bdesc), ("og:description", bdesc), ("twitter:description", bdesc), ("og:title", bt), ("twitter:title", bt), ("og:image:alt", bt), ("og:locale", "bn_BD"), ("og:url", me)):
            hd = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + html.escape(v), hd)
        hd = re.sub(r"<title>.*?</title>", lambda m: f"<title>{html.escape(bt)}</title>", hd, flags=re.S); hd = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + me, hd)
        kind = "CollectionPage" if path in ("films/", "facts/", "carousels/") or path.startswith("topics/") else "WebPage"
        ld = {"@context": "https://schema.org", "@graph": [bp.org(), bp.website(), {"@type": kind, "@id": me, "url": me, "name": bt, "description": bdesc, "inLanguage": "bn", "isPartOf": {"@id": SITE + "#website"}, "translationOfWork": {"@id": en}}]}
        hd = re.sub(r'(<script type="application/ld\+json">).*?(</script>)', lambda m: m[1] + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + m[2], hd, flags=re.S)
        bd = re.sub(r'<details class="lang-menu">.*?</details>', lambda m: "\x03", bd, flags=re.S); bd = re.sub(r'<span class="foot-lang">.*?</span>', "\x04", bd); bd = re.sub(r'<div class="langs">.*?</div>', "\x05", bd)
        bd = IDX(bd)
        bd = body(bd, path).replace("\x03", bp.lang_menu(en, "bn", bp.twins_of(en))).replace("\x04", f'<span class="foot-lang">{bp.lang_links(en, bp.twins_of(en), "bn")}</span>').replace("\x05", f'<div class="langs">{bp.lang_links(en, bp.twins_of(en), "bn", "1")}</div>')
    out = WEB / "bn" / (path + "index.html" if path == "" or path.endswith("/") else path); out.parent.mkdir(parents=True, exist_ok=True)
    page = (hd + bd).replace('<html lang="en">', '<html lang="bn">'); out.write_text(page, encoding="utf-8")
    return hashlib.sha256(re.sub(r"\?v=\w+", "", bd).replace(SITE, "").encode()).hexdigest()[:16]
DESC = {k: html.unescape(bb.bn(v)) for k, v in {
 "films/": "Each Dot-এর সব ফিল্মের গল্প বাংলায় পড়ুন: সংক্ষিপ্ত উত্তর, মূল তথ্য ও সূত্র। ফিল্মগুলো ইংরেজিতে, সঙ্গে বাংলা সাবটাইটেল।",
 "facts/": "ইতিহাস, শহর, প্রকৃতি, মানুষ ও নকশা নিয়ে সংক্ষিপ্ত তথ্য, প্রতিটির সঙ্গে সংশ্লিষ্ট ফিল্ম ও সূত্র।",
 "carousels/": "Each Dot-এর সব ক্যারোসেল ফ্রি PDF হিসেবে ডাউনলোড করুন: সংসদ ভবন, টাকা, পতাকা, মসলিন, সুন্দরবনসহ আরও কিছু। PDF-এর লেখা ইংরেজিতে।",
 "library/": "Each Dot-এর সব ক্যারোসেল, PDF হিসেবে।", "pack/thanks/": "ডাউনলোড খুলতে আপনার ইমেইল ঠিকানা নিশ্চিত করুন।", "404.html": "পেজটি এখানে নেই।",
 "": "প্রতিদিনের চেনা পৃথিবীর আড়ালে থাকা গল্প, নকশার সিদ্ধান্ত ও অজানা যোগসূত্র। প্রতিটি ফিল্মে একটি প্রশ্নের উত্তর দেওয়া হয় মানচিত্র, সংখ্যা ও চিত্রের মাধ্যমে।",
 "about/": "ইতিহাস, শহর, স্থাপত্য, ভূগোল ও জনসংখ্যা নিয়ে সংক্ষিপ্ত ফিল্ম তৈরি করে Each Dot। আমাদের কাজ ও ভুল সংশোধনের নিয়ম।",
 "method/": "Each Dot যেভাবে একটি ফিল্মের গবেষণা করে: মূল সূত্র, যাচাই করা সংখ্যা, প্রকৃত মানচিত্র ও তারিখসহ সংশোধন।",
 "press/": "সংবাদমাধ্যম ও শিক্ষকদের জন্য Each Dot: ফিল্ম, তথ্য, ফ্রি ডেটা ফাইল ও PDF ব্যবহারের নিয়ম।",
 "topics/bangladesh-explained/": "বাংলাদেশের পতাকা, টাকা, পাহাড়পুর, মসলিন ও সুন্দরবনের গল্প, সময়রেখা ও সূত্রসহ।",
 "topics/world-rankings/": "সবচেয়ে বড় শহর, সাম্রাজ্য, ধর্ম ও ভাষা, সবচেয়ে বেশি পোশাক রপ্তানি ও বায়ুদূষণ: শীর্ষে কোন দেশ বা শহর এবং হিসাবটি কীভাবে করা হয়েছে।",
 "topics/architecture-of-bangladesh/": "পাহাড়পুর বিহার, বিনত বিবির মসজিদ, আহসান মঞ্জিল ও সংসদ ভবন: চারটি ভবনে 1,200 বছরের স্থাপত্য।"}.items()}
sp_ = HERE / "site_state.json"; old = json.loads(sp_.read_text()) if sp_.exists() else {}; new = {}
for p in PAGES + FILES:
    build(p); page_ = (WEB / "bn" / (p + "index.html" if p == "" or p.endswith("/") else p)).read_text(encoding="utf-8"); o = old.get(p, {})
    seen = re.sub(r"<!--.*?-->|<span class=\"tag\"[^>]*>.*?</span>|<(script|style|svg)\b.*?</\1>|<[^>]+>", " ", page_.partition("<body")[2], flags=re.S)  # words only: code changes must not look like news to search engines
    h = "w" + hashlib.sha256(" ".join(sorted({w for w in seen.split() if not re.search(r"\d", w)})).encode()).hexdigest()[:16]  # sorted, no numbers: Shorts change order with their view counts
    new[p] = {"h": h, "modified": o["modified"]} if o and (o["h"] == h or not o["h"].startswith("w")) else {"h": h, "modified": bp.TODAY}
sp_.write_text(json.dumps(new, indent=1, sort_keys=True))
for f in FILMS:  # film pages: only their links move
    q = WEB / "bn" / f / "index.html"; h = q.read_text(encoding="utf-8")
    q.write_text(re.sub(r'<a [^>]*>', lambda m: m[0] if "hreflang=" in m[0] else re.sub(r'href="([^"]*)"', lambda x: f'href="{link(x[1])}"', m[0]), IDX(h).replace('>WhatsApp Channel</a>', '>WhatsApp চ্যানেল</a>').replace(f'© {bp.datetime.date.today().year} Each Dot', '© ' + bb.dig(str(bp.datetime.date.today().year)) + ' Each Dot').replace('aria-label="Main"', 'aria-label="মূল মেনু"').replace('aria-label="Search films"', 'aria-label="ফিল্ম খুঁজুন"')), encoding="utf-8")
sm = WEB / "sitemap.xml"; t = sm.read_text(encoding="utf-8"); t = re.sub(r"<url><loc>[^<]*/bn/</loc>.*?</url>\n", "", t)
show = [p for p in PAGES if not p.startswith(("pack/", "library/"))]
sm.write_text(t.replace("</urlset>", "\n".join(f"<url><loc>{SITE}bn/{p}</loc><lastmod>{new[p]['modified']}</lastmod></url>" for p in show) + "\n</urlset>"), encoding="utf-8")
print(f"Bangla site: {len(PAGES + FILES)} pages, {len(FILMS)} film pages")
for k, v in MISSING.items(): print("BANGLA MISSING", [v], k)
