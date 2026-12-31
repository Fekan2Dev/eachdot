"""eachdot.org in Hindi or Urdu: python3 -I site_lang.py hi|ur. build_pages.py runs it last, after the Bangla one.
Reads every finished English page and swaps each piece of text using hi.json / ur.json (English text -> translation).
Text with no translation stays English and is listed as MISSING. A film page is made once its question and answer are translated."""
import re, json, html, unicodedata, shutil, sys, importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent; WEB = HERE.parents[1]; LG = sys.argv[1]
sp = importlib.util.spec_from_file_location("bp", WEB / "tools/build_pages.py"); bp = importlib.util.module_from_spec(sp); sp.loader.exec_module(bp)
SITE = bp.SITE; bp.TOPICS[:] = json.loads((WEB / "tools/topics.json").read_text())
C = json.loads((WEB / "tools/content.json").read_text()); YT = json.loads((WEB / "tools/yt-cache.json").read_text()); FL = {f["slug"]: f for f in json.loads((WEB / "tools/films.json").read_text())}
bp.HAS_FILM["bn"].update(p.parent.name for p in (WEB / "bn/films").glob("*/index.html")); bp.film_langs()
CFG = {"hi": dict(loc="hi_IN", dir="ltr", dollar="डॉलर", about="लगभग", m="मीटर", big=[(1e9, "अरब"), (1e7, "करोड़"), (1e5, "लाख"), (1e3, "हज़ार")], views="व्यूज़", end="।", date="hi-IN-u-nu-latn", mon="जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर"),
       "ur": dict(loc="ur_PK", dir="rtl", dollar="ڈالر", about="تقریباً", m="میٹر", big=[(1e9, "ارب"), (1e7, "کروڑ"), (1e5, "لاکھ"), (1e3, "ہزار")], views="ویوز", end="۔", date="ur-PK-u-nu-latn", mon="جنوری فروری مارچ اپریل مئی جون جولائی اگست ستمبر اکتوبر نومبر دسمبر")}[LG]
norm = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFC", html.unescape(s).replace("\u00a0", " "))).strip()
T = {norm(k): v for k, v in json.loads((HERE / f"{LG}.json").read_text()).items()}
FILMS = [f"films/{s}/" for s in FL if s in bp.HAS_FILM[LG] and (WEB / f"films/{s}/index.html").exists()]
FILES = ["privacy.html", "terms.html", "data-deletion.html", "404.html"]; HAND = FILES[:3]
PAGES = ["", "films/", "facts/", "carousels/", "library/", "method/", "about/", "press/"] + [f"pack/{p.name}/" for p in (WEB / "pack").iterdir() if (p / "index.html").exists()] + [f"topics/{t['slug']}/" for t in bp.TOPICS]
HAS = set(PAGES + FILES + FILMS)
MONS = "January February March April May June July August September October November December".split()
M3 = {m[:3]: x for m, x in zip(MONS, CFG["mon"].split())}
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?"); MRX = re.compile(r"\b(?:" + "|".join(f"{m}|{m[:3]}" for m in MONS) + r")\b")
key = lambda k: NUM.sub("#", MRX.sub("@", k)); SHAPE = {}
for k, v in T.items():
    if NUM.search(k): SHAPE.setdefault(key(k), []).append((k, v))
SENT = lambda s: re.split(r"(?<=[.?!]) (?=[A-Z0-9])", s); LSENT = lambda s: re.split(r"(?<=[।?!۔؟]) ", s)
ANS = [(norm(C[s]["answer"]), LSENT(T[norm(C[s]["answer"])])) for s in bp.HAS_FILM[LG]]
NAMES = {"Each Dot", "WhatsApp", "Facebook", "YouTube", "Instagram", "TikTok", "LinkedIn", "English", "PDF", "CSV", "eachdotmedia@gmail.com", "GoatCounter", "Kit", "Each Dot Tools", "you@example.com"}
MISSING = {}
short = lambda x: f"{x:.4f}".rstrip("0").rstrip(".")
def shaped(k):
    """The same line with other numbers or dates in it: carry the new ones over, or give up when we cannot be sure."""
    for old, v in SHAPE.get(key(k), []):
        a, b, ok = NUM.findall(old), NUM.findall(k), True
        for x, y in zip(a, b):
            if x != y:
                n = len(re.findall(rf"(?<![\d.,]){re.escape(x)}(?![\d]|[.,]\d)", v))
                if n != 1: ok = False; break
                v = re.sub(rf"(?<![\d.,]){re.escape(x)}(?![\d]|[.,]\d)", "\x01" + y + "\x02", v)
        for x, y in zip(MRX.findall(old), MRX.findall(k)):
            if x != y: v = v.replace(M3[x[:3]], M3[y[:3]], 1)
        if ok: return v.replace("\x01", "").replace("\x02", "")
def tr(s):
    k = norm(s)
    if not re.search("[A-Za-z]", k): return k
    if (j := k.replace(SITE, "https://eachdot.org/")) in T: return T[j].replace("https://eachdot.org/films/", f"{SITE}{LG}/films/").replace("https://eachdot.org/", SITE)  # citation and embed code lead to this language
    if k in NAMES: return k
    if m := re.fullmatch(r"(\$?)([\d.]+) ?([KMB])( views)?", k):
        n = float(m[2]) * {"K": 1e3, "M": 1e6, "B": 1e9}[m[3]]; w, u = next(((w, u) for w, u in CFG["big"] if n >= w), (1, ""))
        return f"{short(round(n / w, 4))} {u}".strip() + (" " + CFG["dollar"] if m[1] else "") + (" " + CFG["views"] if m[4] else "")
    if m := re.fullmatch(r"([~<]?)([\d.]+) (m|µg/m³)", k): return {"~": CFG["about"] + " ", "<": "<", "": ""}[m[1]] + m[2] + " " + (CFG["m"] if m[3] == "m" else m[3])
    if m := re.fullmatch(r"(?:(\d+) )?(" + MRX.pattern + r")(?: (\d{4}))?", k): return " ".join(x for x in (m[1], M3[m[2][:3]], m[3]) if x)
    if " · " in k:
        parts = [tr(x) for x in k.split(" · ")]
        if all(parts): return " · ".join(parts)
    if k.startswith("/ ") and (x := tr(k[2:])): return "/ " + x
    if k.endswith(" →") and (x := T.get(k[:-2])): return x + (" ←" if LG == "ur" else " →")
    for en, b in ANS:  # a card shows the start of a film's answer: take the same share of the translated one
        body = k.rstrip("…").strip()
        if len(body) > 25 and en.startswith(body):
            n, tot = 0, 0
            for x in SENT(en):
                tot += len(x) + 1; n += tot - 1 <= len(body) + 1
            return " ".join(b[:max(1, n)])
    return shaped(k)
def text(raw, page, attr=False, quiet=False):
    if not norm(raw): return raw
    t = tr(raw)
    if t is None:
        if not quiet and re.search("[A-Za-z]{3,}", html.unescape(raw)): MISSING.setdefault(norm(raw), page)
        return raw
    a, b = re.match(r"\s*", raw)[0], re.search(r"\s*$", raw)[0]
    if t[:1] in "।,،۔.:;؛": a = ""
    return a + html.escape(t, quote=attr) + b
def link(u):
    m = re.match(re.escape(SITE) + r"([^?#]*)(.*)$", u)
    return f"{SITE}{LG}/{m[1]}{m[2]}" if m and m[1] in HAS else u
def pins(m):
    d = json.loads(html.unescape(m[1]))
    for f in d["f"]: f["q"] = tr(f["q"]) or f["q"]; f["u"] = link(f["u"])
    for c in d["c"]: c["n"] = T.get(c["n"]) or (MISSING.setdefault(c["n"], "globe"), c["n"])[1]
    return f"data-pins='{html.escape(json.dumps(d, ensure_ascii=False, separators=(',', ':')))}'"
def variants(m):
    d = json.loads(html.unescape(m[1]))
    for v in d:
        for k in ("label", "cap"):
            if v.get(k): v[k] = tr(v[k]) or (MISSING.setdefault(v[k], "3D"), v[k])[1]
    return "data-variants='" + html.escape(json.dumps(d, ensure_ascii=False)) + "'"
ATTR = re.compile(r'\s(alt|title|aria-label|placeholder|data-name|data-title|data-blurb)="([^"]*[A-Za-z][^"]*)"')
def tag(t, page):
    t = re.sub(r"data-pins='([^']*)'", pins, t); t = re.sub(r"data-variants='([^']*)'", variants, t); t = ATTR.sub(lambda m: f' {m[1]}="{text(m[2], page, True)}"', t)
    if t.startswith("<a ") and "hreflang=" not in t: t = re.sub(r'href="([^"]*)"', lambda m: f'href="{link(m[1])}"', t)
    if 'data-yt="' in t: t = re.sub(r'(data-yt="[^"]*")(?: data-params="[^"]*")?', rf'\1 data-params="&hl={LG}&cc_lang_pref={LG}&cc_load_policy=1"', t)
    return t
def body(h, page):
    keep = []
    def hold(m): keep.append(m[0]); return f"\x03{len(keep) - 1}\x04"
    h = re.sub(r'<ol class="src".*?</ol>|<(?:pre|code|textarea)\b.*?</(?:pre|code|textarea)>', lambda m: hold(m) if "class=\"src\"" not in m[0] else (keep.append(m[0].replace('<ol class="src"', '<ol class="src" lang="en" dir="ltr"')), f"\x03{len(keep) - 1}\x04")[1], h, flags=re.S)
    out, skip = [], None
    for x in re.split(r"(<!--.*?-->|<[^>]+>|\x03\d+\x04)", h, flags=re.S):
        if skip:
            out.append(x)
            if x == f"</{skip}>": skip = None
        elif x.startswith("\x03"): out.append(keep[int(x[1:-1])])
        elif x.startswith("<"):
            if m := re.match(r"<(script|style|svg)\b", x): skip = m[1]; out.append(x)
            else: out.append(tag(x, page))
        elif x.strip() == "." and out and out[-1].startswith("<") and not out[-1].startswith("</"): out.append(x)  # the dot of the logo
        elif x.strip() == "." and norm(x) not in T: out.append(x.replace(".", CFG["end"]))
        else:
            y = text(x, page, quiet=bool(out) and out[-1].startswith('<a href="http') and SITE not in out[-1])
            if y[:1].isalpha() and out and out[-1] == "</a>" and not x[:1].isalnum(): y = " " + y  # English put a comma or full stop here, this language goes on with a word
            out.append(y)
    return "".join(out)
INDEX = [{**x, "q": tr(x["q"]) or x["q"], "u": link(x["u"]), "t": " · ".join(tr(g) or g for g in x["t"].split(" · ")), "k": x["q"]} for x in json.loads(re.search(r'id="ed-index">(.*?)</script>', (WEB / "index.html").read_text(encoding="utf-8"), re.S)[1])]
INDEX = json.dumps(INDEX, ensure_ascii=False).replace("</", "<\\/")
def build(path):
    folder = path == "" or path.endswith("/"); src = WEB / path / "index.html" if folder else WEB / path
    h = unicodedata.normalize("NFC", src.read_text(encoding="utf-8")); en, me = SITE + path, f"{SITE}{LG}/{path}"; tw = bp.twins_of(en)
    hd, sep, bd = h.partition("<body"); bd = sep + bd
    title = norm(re.search(r"<title>(.*?)</title>", hd, re.S)[1]); bt = tr(title) or (MISSING.setdefault(title, path), title)[1]
    hd = re.sub(r"<title>.*?</title>", lambda m: f"<title>{html.escape(bt)}</title>", hd, flags=re.S); hd = re.sub(r'(<script src="[^"]*lang\.js(?:\?v=\w+)?")(?: data-\w+="[^"]*")+', r"\1", hd)
    if path in HAND:
        hd = hd.replace('href="assets/', 'href="../assets/').replace('src="assets/', 'src="../assets/')
        bd = re.sub(r' · <a href="(?:bn|hi|ur)/[^>]*hreflang[^>]*>[^<]*</a>', "", bd).replace("<br>©", "\x05<br>©")
        bd = body(bd, path).replace('src="assets/', 'src="../assets/').replace("\x05", "".join(f' · <a href="../{"" if k == "en" else k + "/"}{path}" lang="{k}" hreflang="{k}">{n}</a>' for k, n in [("en", "English"), *bp.LANGS.items()] if k != LG))
        note = T["This is a translation for convenience. If the two texts differ, the English page applies."]
        bd = bd.replace("</h1>", f'</h1>\n<p class="muted">{note} <a href="../{path}" lang="en" hreflang="en">English</a></p>', 1)
    else:
        desc = norm(re.search(r'<meta name="description" content="([^"]*)"', hd)[1]); d = tr(desc) or (MISSING.setdefault(desc, path + " (description)"), desc)[1]
        if d.endswith("…") and (m := re.match(r"(?s)(.{60,}[।?۔؟])", d)): d = m[1]  # end on a whole sentence
        for k, v in (("description", d), ("og:description", d), ("twitter:description", d), ("og:title", bt), ("twitter:title", bt), ("og:image:alt", bt), ("og:locale", CFG["loc"]), ("og:url", me)):
            hd = re.sub(rf'(<meta (?:name|property)="{k}" content=")[^"]*', lambda m: m[1] + html.escape(v), hd)
        hd = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m[1] + me, hd)
        node = {"@type": "CollectionPage" if path in ("films/", "facts/", "carousels/") or path.startswith("topics/") else "WebPage", "@id": me, "url": me, "name": bt, "headline": bt, "description": d, "inLanguage": LG, "isPartOf": {"@id": SITE + "#site"}, "publisher": {"@id": SITE + "#org"}, "translationOfWork": {"@id": en}}
        graph = [bp.org(), bp.website(), node]
        if path in FILMS:
            s = path.split("/")[1]; c = C[s]; fid = FL[s]["id"]; node.update({"name": tr(c["question"]), "mainEntity": {"@id": en + "#video"}, "primaryImageOfPage": f"https://i.ytimg.com/vi/{fid}/maxresdefault.jpg", "datePublished": YT[fid]["date"][:10]})
            qa = [(tr(a), tr(b)) for a, b in ((x["q"], x["a"]) if isinstance(x, dict) else x for x in c.get("qa") or c.get("faq") or [])]
            if qa and all(a and b for a, b in qa): graph.append({"@type": "FAQPage", "inLanguage": LG, "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in qa]})
        hd = re.sub(r'(<script type="application/ld\+json">).*?(</script>)', lambda m: m[1] + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/") + m[2], hd, flags=re.S)
        for rx, c in ((r'<details class="lang-menu">.*?</details>', "\x06"), (r'<span class="foot-lang">.*?</span>', "\x07"), (r'<div class="langs">.*?</div>', "\x08")): bd = re.sub(rx, c, bd, flags=re.S)
        bd = re.sub(r'(<script type="application/json" id="ed-index">).*?(</script>)', lambda m: m[1] + INDEX + m[2], bd, flags=re.S)
        bd = body(bd, path).replace("\x06", bp.lang_menu(en, LG, tw)).replace("\x07", f'<span class="foot-lang">{bp.lang_links(en, tw, LG)}</span>').replace("\x08", f'<div class="langs">{bp.lang_links(en, tw, LG, "1")}</div>')
        bd = re.sub(r'(<script src="[^"]*assets/)site\.js', lambda m: f'{m[1]}msg-{LG}.js?v={bp.ver(f"msg-{LG}.js")}" defer></script>\n{m[0]}', bd)
    if path in FILMS: bd = bd.replace("<td>English</td>", "<td>" + {"hi": "अंग्रेज़ी", "ur": "انگریزی"}[LG] + "</td>")
    bd = bd.replace("~300,000", {"hi": "~3 लाख", "ur": "~3 لاکھ"}[LG])
    if path == "method/" and LG == "hi": bd = bd.replace("<b>" + T["Start with a question"], "<b>एक सवाल से शुरुआत करना", 1)
    if LG == "ur":  # right to left: forward arrows point left
        bd = bd.replace('<span class="arrow">→</span>', '<span class="arrow">←</span>')
        bd = re.sub(r'(data-scroll="(-?1)"[^>]*>)[←→]', lambda m: m[1] + ("→" if m[2] == "-1" else "←"), bd)
    if path in FILMS: bd = bd.replace('<p class="updated">', '<p class="updated">' + {"hi": "आवाज़ अंग्रेज़ी में, सबटाइटल हिंदी में", "ur": "آواز انگریزی میں، سب ٹائٹل اردو میں"}[LG] + " · ", 1)
    out = WEB / LG / (path + "index.html" if folder else path); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text((hd + bd).replace('<html lang="en">', f'<html lang="{LG}" dir="{CFG["dir"]}">'), encoding="utf-8")
JS = json.loads((HERE / "messages.json").read_text())
(WEB / f"assets/msg-{LG}.js").write_text("/* Lines written by site.js, in this language */\nwindow.ED_MSG = " + json.dumps({**{k: T[norm(k)] for k in JS}, "en-GB": CFG["date"]}, ensure_ascii=False, indent=0) + ";\n", encoding="utf-8")
for p in PAGES + FILES + FILMS: build(p)
sm = WEB / "sitemap.xml"; t = re.sub(rf"<url><loc>[^<]*/{LG}/[^<]*</loc>.*?</url>\n?", "", sm.read_text(encoding="utf-8"), flags=re.S)
mod = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", t))
show = [p for p in PAGES + FILMS if not p.startswith(("pack/", "library/"))]
sm.write_text(t.replace("</urlset>", "\n".join(f"<url><loc>{SITE}{LG}/{p}</loc><lastmod>{mod.get(SITE + p, bp.TODAY)}</lastmod></url>" for p in show) + "\n</urlset>"), encoding="utf-8")
print(f"{LG} site: {len(PAGES + FILES)} pages, {len(FILMS)} film pages")
for k, v in MISSING.items(): print(LG.upper(), "MISSING", [v], k)
