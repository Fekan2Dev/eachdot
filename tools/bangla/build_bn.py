"""The Bangla side of eachdot.org: one page per film in content_bn.py (site_bn.py makes every other page).
build_pages.py runs this at the end of every build. A film without Bangla text simply has no Bangla page and no switch."""
import re, json, unicodedata, html, hashlib, importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent; WEB = HERE.parents[1]; DOCS = WEB.parents[1]
def load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
bp = load("bp", WEB / "tools/build_pages.py"); cb = load("cb", HERE / "content_bn.py"); FIX = load("fx", HERE / "fixes_bn.py").FIX; ROOT = LIVE = bp.SITE
bp.TOPICS[:] = json.loads((WEB / "tools/topics.json").read_text())
C = json.loads((WEB / "tools/content.json").read_text()); FL = json.loads((WEB / "tools/films.json").read_text()); YT = json.loads((WEB / "tools/yt-cache.json").read_text()); BY = json.loads((HERE / "yt_bn.json").read_text())
F = {f["slug"]: f for f in FL if f["slug"] in cb.P and f["id"] in YT and f["slug"] in C}; esc = html.escape; D = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
TN = {"history-of-dhaka": "ঢাকার ইতিহাস", "bangladesh-explained": "সহজ ভাষায় বাংলাদেশ", "world-rankings": "বিশ্ব র‍্যাঙ্কিং", "architecture-of-bangladesh": "বাংলাদেশের স্থাপত্য"}
bp.HAS_FILM["bn"].update(F); bp.film_langs()
CUR = ""  # the film being built
KEEP_MILLION = ("biggest-empires-in-history", "biggest-clothing-exporters-1980-2024")  # areas and dollars stay in মিলিয়ন / বিলিয়ন
def crore(m):
    """37.0 মিলিয়ন -> 3 কোটি 70 লাখ (owner's choice, 30 Dec 2026). Money and areas are left alone."""
    lakh = round(float(m[1].translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")).replace(",", "")) * (10 if m[2] in "মম" else 10000), 1)
    c, l = int(lakh // 100), round(lakh % 100, 1); l = int(l) if l == int(l) else l
    if isinstance(l, float) and m[3] is None:
        t = round((l % 1) * 100); l = f"{int(l)} লাখ {t} হাজার"; return (f"{c:,} কোটি " if c else "") + l
    end = {None: ("", ""), "ের": ("র", "ের"), "ে": ("তে", "ে")}[m[3]]
    return (f"{c:,} কোটি" + (" " if l else end[0]) if c else "") + (f"{l} লাখ{end[1]}" if l else "")
def dig(s):
    """Bangla digits, but not inside English names (The 2018 Revision, CC BY 3.0) or PM2.5."""
    s = s.replace("আদর্শ আরবি", "প্রমিত আরবি").replace("গম্বুজ, মিনার না", "গম্বুজ, টাওয়ার না")
    s = re.sub(r"(?<=\d)\s?M\b(?! ?[a-z])", " মিলিয়ন", s); s = re.sub(r"(?<=\d)\s?B\b", " বিলিয়ন", s).replace("PM2.5", "PM\x01")
    s = re.sub(r"(মিলিয়ন|বিলিয়ন)-এ(?=[\s,।;])", r"\1ে", s).replace("US ডলার", "মার্কিন ডলার").replace("মিলিয়ন km²", "মিলিয়ন বর্গকিমি").replace("বর্গকিমি-এ", "বর্গকিলোমিটারে")
    s = re.sub("\\$([\\d.,]+)[ \u00a0]([মব]িলি(?:\u09df|\u09af\u09bc)ন)(ের|ে)?", lambda m: f"{m[1]} {m[2]} ডলার{m[3] or ''}", s).replace("\x02", "$")  # prose says ডলার, tables keep $
    if CUR not in KEEP_MILLION: s = re.sub("(?<![\\d.,$\x02])([\\d,]*\\d(?:\\.\\d+)?)[ \u00a0]([মব])িলি(?:\u09df|\u09af\u09bc)ন(ের|ে)?(?! ?(?:ডলার|বর্গ|মার্কিন|রুপি))", crore, s)
    out, i = "", 0
    for m in re.finditer(r"[A-Za-z][A-Za-z.:]*(?:[ :(/-]+[A-Za-z0-9.:]+)*", s): out += s[i:m.start()].translate(D) + m.group(0); i = m.end()
    return (out + s[i:].translate(D)).replace("PM\x01", "PM2.5")
bn = lambda s: re.sub(r"(?<=[০-৯]) (?=মিলিয়ন|বিলিয়ন|সাল|বর্গ|মিটার|কোটি|লাখ|হাজার|%|km)", "\u00a0", esc(dig(s), quote=False))
def cell(c, plain=False):
    m = re.match(r"^(.*?)\s*(\$?\d[\d.,]*)\s*(M km²|M|B|BCE)?$", c)
    if not m: return ", ".join(cb.N[x] for x in c.split(", "))
    if CUR not in KEEP_MILLION and m[3] in ("M", "B") and "$" not in m[2]:  # people: কোটি in tables, লাখ below one কোটি
        if m[2] == "0": return "0"
        v = float(m[2].replace(",", "")) * (0.1 if m[3] == "M" else 100); who = (cb.N[m[1]] + " ") if m[1] else ""
        return who + (f"{v:.2f}" if plain else f"{v:.2f}".rstrip("0").rstrip(".") + " কোটি" if v >= 1 else f"{v * 100:.1f}".rstrip("0").rstrip(".") + " লাখ")
    u = {"M km²": " মিলিয়ন বর্গকিমি", "M": " মিলিয়ন", "B": " বিলিয়ন", None: ""}[m[3]]
    return ((cb.N[m[1]] + " ") if m[1] else "") + m[2].replace("$", "\x02") + ("" if plain else u)
def cues(slug):
    if slug in TX and not (DOCS / F[slug]["srt"].replace(".en.srt", ".bn.srt")).exists(): return []  # the written Bangla is used anyway
    t = (DOCS / F[slug]["srt"].replace(".en.srt", ".bn.srt")).read_text(encoding="utf-8-sig").replace("\r", ""); r = []
    for b in re.split(r"\n\s*\n", t.strip()):
        L = b.split("\n"); k = next(i for i, l in enumerate(L) if "-->" in l); h, m, s = L[k][:8].split(":")
        r.append((int(h) * 3600 + int(m) * 60 + int(s), " ".join(L[k + 1:]).strip()))
    return r
def story(slug):
    """Race films have almost no voice: use the Bangla YouTube description instead of a transcript."""
    r = []
    for l in BY[slug]["desc"].split("\n"):
        if re.match(r"অধ্যায়|সময়সূচি", l): break
        if l.strip() and not re.search(r"https?://|^#|^সূত্র|^তুলনা|^ডেটা|^উৎস|^Each Dot|^ছবির কৃতিত্ব|\?$|কমেন্ট", l): r.append(l.strip())
    return r
mm = lambda s: f"{s // 60}:{s % 60:02d}"
def card(s): return f'<a class="card" href="{ROOT}bn/films/{s}/"><div class="thumb"><img src="https://i.ytimg.com/vi/{F[s]["id"]}/hqdefault.jpg" alt="" width="480" height="270" loading="lazy" style="object-fit:cover"></div><h3>{bn(cb.P[s]["q"])}</h3></a>'
T = [('<html lang="en">', '<html lang="bn">'), ('content="en_US"', 'content="bn_BD"'), ('Skip to content', 'মূল লেখায় যান'), ('>Films</a>', '>ফিল্ম</a>'), ('>Facts</a>', '>তথ্য</a>'), ('>Free PDFs</a>', '>ফ্রি PDF</a>'),
     ('>About</a>', '>আমাদের কথা</a>'), ('>Subscribe</a>', '>সাবস্ক্রাইব</a>'), ('<span>Search</span>', '<span>খুঁজুন</span>'), ('>Random film</a>', '>যেকোনো ফিল্ম</a>'),
     ('Free downloads</span>', 'ফ্রি ডাউনলোড</span>'), ('Every carousel, plus the sources behind every film.', 'সব ক্যারোসেল, সঙ্গে প্রতিটা ফিল্মের সূত্র।'),
     ('Enter your email to download all our carousels as PDFs. Then one email for each new film, with its sources and a fact we cut. No spam. Unsubscribe any time.', 'ইমেইল দিন, সব ক্যারোসেল PDF হিসেবে নামিয়ে নিন। তারপর প্রতিটা নতুন ফিল্মের জন্য একটা ইমেইল, ইংরেজিতে, সঙ্গে তার সূত্র আর বাদ পড়া একটা তথ্য। কোনো স্প্যাম নেই, যেকোনো সময় বন্ধ করা যায়।'),
     ('>Email address</label>', '>ইমেইল</label>'), ('placeholder="Your email address"', 'placeholder="আপনার ইমেইল"'), ('Get the downloads', 'ডাউনলোড করুন'),
     ('Your address is used only for these emails. ', 'আপনার ইমেইল শুধু এই কাজেই ব্যবহার হয়। '), ('Privacy policy</a></p>', 'গোপনীয়তা নীতি</a></p>'),
     (bp.INTRO + '</p><p class="mono">Each dot, connected.</p>', 'প্রতিদিন যে পৃথিবী দেখি, তার পেছনের গল্প, নকশা আর লুকানো যোগসূত্র।</p>'),
     ('<h4>Explore</h4>', '<h4>দেখুন</h4>'), ('>All films</a>', '>সব ফিল্ম</a>'), ('>History of Dhaka</a><a', '>ঢাকার ইতিহাস</a><a'), ('>Bangladesh, explained</a>', '>সহজ ভাষায় বাংলাদেশ</a>'), ('>World rankings</a>', '>বিশ্ব র‍্যাঙ্কিং</a>'), ('>Architecture of Bangladesh</a>', '>বাংলাদেশের স্থাপত্য</a>'), ('>Free carousels</a>', '>ফ্রি ক্যারোসেল</a>'),
     ('<h4>Trust</h4>', '<h4>ভরসা</h4>'), ('>About us</a>', '>আমাদের কথা</a>'), ('>Corrections</a>', '>ভুল সংশোধন</a>'), ('>Press and teachers</a>', '>সংবাদমাধ্যম ও শিক্ষকদের জন্য</a>'), ('<h4>Follow</h4>', '<h4>ফলো করুন</h4>'),
     ('Privacy policy</a><a', 'গোপনীয়তা নীতি</a><a'), ('>Terms of service</a>', '>ব্যবহারের শর্ত</a>')]

# The menus, sign-up box and footer use the same wording as the rest of the Bangla site (site_1.txt)
SAY = dict(l.split(" => ", 1) for l in (HERE / "site_1.txt").read_text(encoding="utf-8").splitlines() if " => " in l and not l.startswith("#"))
def said(a, b):
    if a.startswith(("<html", "content=")): return b
    if a.startswith(bp.INTRO): return f'{SAY[bp.INTRO]}</p><p class="mono">{SAY["Each dot, connected."]}</p>'
    tail = " " if a.endswith(" ") else ""
    if a.strip() in SAY: return SAY[a.strip()] + tail
    if m := re.match(r'placeholder="(.*)"$', a): return f'placeholder="{SAY[m[1]]}"'
    hit = [0]
    def one(m):
        if m[0].strip() in SAY: hit[0] += 1; return SAY[m[0].strip()]
        return m[0]
    out = re.sub(r"(?:(?<=>)|^)[^<>]+(?=<|$)", one, a)
    assert hit[0], f"no Bangla in site_1.txt for {a}"
    return out
T = [(a, said(a, b)) for a, b in T]

TX = json.loads((HERE / "tx_bn.json").read_text()) if (HERE / "tx_bn.json").exists() else {}
STATE_P = HERE / "state.json"; STATE = json.loads(STATE_P.read_text()) if STATE_P.exists() else {}
bp.SEARCH_INDEX = json.dumps([{"q": dig(cb.P[s]["q"]), "u": f"{ROOT}bn/films/{s}/", "t": f["short"] if "short" in f else "", "f": "", "n": k, "k": C[s]["question"]} for k, (s, f) in enumerate(F.items(), 1)], ensure_ascii=False).replace("</", "<\\/")
def fixed(slug, page):
    """Apply fixes_bn.py to the text between the tags. Spaces may be plain or non-breaking; য় ড় ঢ় may be stored in two ways."""
    N = lambda x: unicodedata.normalize("NFC", x)
    page = N(page)
    if slug == "dhaka-city-of-mosques": page = re.sub(N(r">([^<>]*: )?শব্দ<"), lambda m: ">" + (m[1] or "") + N("আজানের ধ্বনি<"), page)
    for a, b in FIX["*"] + ([] if slug in TX else FIX.get(slug, [])):
        rx = re.compile("[ \u00a0]".join(re.escape(w) for w in N(a).split(" ")) + r"(?![^<>]*>)")
        page, n = rx.subn(lambda m: bn(b), page)
        assert n or (a, b) in FIX["*"], f"fixes_bn.py: not found in {slug}: {a}"
    return re.sub(r"ইউনেস্কো(?=:? [A-Z])", "UNESCO", page)  # English source names stay as published
def wrap(title, desc, path, en, ld, img, main, active):
    final = LIVE + path; page = bp.head(title, desc, ROOT + path, ld, img, "video.other" if "films/" in path else "website") + bp.nav(active, en, "bn") + main + bp.footer(en=en, lang="bn")
    for a, b in T:
        assert a in page, a; page = page.replace(a, b)
    page = page.replace('>How we research</a>', f'>{SAY["How we research"]}</a>')
    page = re.sub(r'(<a[^>]*href=")' + re.escape(ROOT) + r'films/("[^>]*>(?:সব )?ফিল্ম</a>)', r"\1" + ROOT + r"bn/films/\2", page)
    out = WEB / path; out.mkdir(parents=True, exist_ok=True); (out / "index.html").write_text(page, encoding="utf-8")
    h = hashlib.sha256(re.sub(r"\?v=\w+|(?s:<script.*?</script>)", "", main).replace(ROOT, "").encode()).hexdigest()[:16]
    if STATE.get(path, {}).get("h") != h: STATE[path] = {"h": h, "modified": bp.TODAY}
    left = [x for x in re.findall(r">([^<>]*[A-Za-z]{3,}[^<>]*)<", re.sub(r'(?s)<(script|style).*?</\1>|<ol class="src".*?</ol>', "", page)) if x.strip()]
    return len(page), [x for x in left if not re.search("[অ-হ]", x)]
def film(slug):
    global CUR; CUR = slug
    p, e, f = cb.P[slug], C[slug], F[slug]; fid = f["id"]; q = p["q"]; ch = [tuple(x) for x in BY[slug]["ch"]]; cu = cues(slug); en = LIVE + f"films/{slug}/"; path = f"bn/films/{slug}/"; final = LIVE + path
    parts = [(s, n, " ".join(t for c, t in cu if (s if i else 0) <= c < (ch[i + 1][0] if i + 1 < len(ch) else 9999))) for i, (s, n) in enumerate(ch)]
    for i in range(len(parts) - 1):   # a sentence cut by a chapter mark moves whole to the next chapter
        m = re.match(r"(?s)(.*[।?!.]) +([^।?!]+)$", parts[i][2].rstrip())
        if m and parts[i][2].rstrip()[-1] not in "।?!.:”’": parts[i] = (*parts[i][:2], m[1]); parts[i+1] = (*parts[i+1][:2], m[2] + " " + parts[i+1][2])
    if slug in TX:  # written Bangla (tools/bangla/tx_bn.json) instead of the subtitle lines
        ch = [(s, n) for (s, _), n in zip(ch, TX[slug]["chapters"])]
    race = (sum(len(t) for *_, t in parts) < 900 and not p.get("voiced")) or bool(e.get("table"))
    if slug in TX and not race: parts = [(s, n, x[1]) for (s, n), x in zip(ch, TX[slug]["parts"])]
    if race: tx, th = "".join(f"<p>{bn(l)}</p>" for l in ([x[1] for x in TX[slug]["parts"]] if slug in TX else story(slug))), "বিস্তারিত"
    else: tx, th = "".join(f'<h3 id="t{s}">{bn(n)}</h3><p>{bn(t)}</p>' for s, n, t in parts if t), "ফিল্মের সম্পূর্ণ লিখিত রূপ"
    ids = set() if race else {s for s, n, t in parts if t}
    yt = lambda s: f"https://www.youtube.com/watch?v={fid}&amp;t={s}s"
    chap = "".join(f'<li><a class="mono" href="{yt(s)}">{bn(mm(s))}</a><a href="{"#t%d" % s if s in ids else yt(s)}">{bn(n)}</a></li>' for s, n in ch)
    tb = ""
    if p.get("t"):
        t, H, note = p["t"]; R = e["table"]["rows"]
        tb = (f'<h2 id="data">{bn(t)}</h2><div class="tbl" tabindex="0" role="region" aria-label="{bn(t)}"><table><thead><tr>' + "".join(f'<th scope="col">{bn(h)}</th>' for h in H) + "</tr></thead><tbody>"
              + "".join("<tr>" + "".join(f'<th scope="row">{bn(cell(c, slug.startswith("biggest-cities")))}</th>' if i == 0 else f"<td>{bn(cell(c, slug.startswith("biggest-cities")))}</td>" for i, c in enumerate(r)) + "</tr>" for r in R) + f'</tbody></table></div><p class="tbl-note">{bn(note)}'
              + (f' <a href="{LIVE}data/{e["table"]["csv"]}" download>সম্পূর্ণ তালিকা ডাউনলোড করুন (CSV, ইংরেজিতে)</a>' if e["table"].get("csv") else "") + "</p>")
    mine = [t for t in bp.TOPICS if slug in t["films"]]; nx = []
    for s in [x for t in mine for x in t["films"]] + list(F):
        if s != slug and s not in nx: nx.append(s)
    k = list(F).index(slug); same = [s for s in nx if any(s in t["films"] for t in mine)]; same = same[k % max(1, len(same)):] + same[:k % max(1, len(same))]; nx = (same + [s for s in nx if s not in same])[:3]
    pl = e.get("place"); where = f'<h2>স্থানটি কোথায়</h2><div class="where"><img src="{ROOT}assets/globes/{pl["lat"]:.2f}_{pl["lon"]:.2f}.svg" alt="" width="180" height="180" loading="lazy"><div><b>{bn(p["place"])}</b></div></div>' if pl else ""
    srcs = "".join(f'<li>' + (f'<a href="{esc(s["url"])}">{esc(s["name"])}</a>' if s.get("url") else esc(s["name"])) + "</li>" for s in e["sources"])
    cr = f' / <a href="{LIVE}topics/{mine[0]["slug"]}/">{TN[mine[0]["slug"]]}</a>' if mine else ""
    note = "ধারাভাষ্য ইংরেজিতে, সাবটাইটেল বাংলায়" if not race else "লেখা ইংরেজিতে, সাবটাইটেল বাংলায়"
    main = f"""<main id="main" class="narrow fp">
<div class="crumb"><a href="{LIVE}">Each Dot</a> / <a href="{ROOT}bn/films/">ফিল্ম</a>{cr}</div>
<div class="langs">{bp.lang_links(en, bp.twins_of(en), "bn", "1")}</div>
<h1>{bn(q)}</h1>
<p class="updated">{bn(mm(int(YT[fid]["secs"])))} মিনিট · {note}</p>
<div class="answer"><span class="kicker">সংক্ষিপ্ত উত্তর</span><p>{bn(p["a"])}</p></div>
<div class="video lite" data-yt="{fid}" data-params="&hl=bn&cc_lang_pref=bn&cc_load_policy=1" data-title="{bn(q)}"><img src="https://i.ytimg.com/vi_webp/{fid}/maxresdefault.webp" alt="ফিল্মের কভার: {bn(q)}" width="1280" height="720" fetchpriority="high"><a class="lite-play" href="https://www.youtube.com/watch?v={fid}" aria-label="ফিল্মটি চালান"><i></i></a></div>
<div class="share-row"><span class="mono">শেয়ার করুন</span><a class="pill" href="https://wa.me/?text={bp.quote(dig(q) + ' ' + final)}">WhatsApp</a><a class="pill" href="https://www.facebook.com/sharer/sharer.php?u={bp.quote(final)}">Facebook</a><span class="spacer"></span><a class="yt-out" href="https://www.youtube.com/watch?v={fid}">YouTube-এ দেখুন ↗</a></div>
<h2>মূল তথ্য</h2><ul class="facts">{''.join(f'<li><b>{bn(v)}</b>{bn(l)}</li>' for v, l in p["f"])}</ul>
{tb}
<h2>প্রশ্ন ও উত্তর</h2><div class="qa">{''.join(f'<h3>{bn(a)}</h3><p>{bn(b)}</p>' for a, b in p["qa"])}</div>
<h2>ফিল্মে যা আছে</h2><ul class="chap">{chap}</ul>
{where}
<h2>{th}</h2><div class="transcript">{tx}</div>
<h2>সূত্র</h2><ol class="src" lang="en">{srcs}</ol>
<div class="q"><span class="kicker">আপনার কাছে প্রশ্ন</span><p>{bn(p["ask"])}</p><a class="btn" data-external href="https://www.youtube.com/watch?v={fid}" target="_blank" rel="noopener">YouTube-এ মতামত জানান →</a></div>
<h2>আরও দেখুন</h2><div class="cards next">{''.join(card(s) for s in nx)}</div></main>
"""
    ld = {"@context": "https://schema.org", "@graph": [bp.org(), bp.website(), {"@type": "WebPage", "@id": final, "url": final, "name": dig(q), "description": dig(p["a"]), "inLanguage": "bn", "translationOfWork": {"@id": en}, "headline": dig(q), "mainEntity": {"@id": en + "#video"}, "primaryImageOfPage": f"https://i.ytimg.com/vi/{fid}/maxresdefault.jpg", "datePublished": YT[fid]["date"][:10], "publisher": {"@id": LIVE + "#org"}, "isPartOf": {"@id": LIVE + "#site"}}, {"@type": "FAQPage", "inLanguage": "bn", "mainEntity": [{"@type": "Question", "name": dig(a), "acceptedAnswer": {"@type": "Answer", "text": dig(b)}} for a, b in p["qa"]]}]}
    d = ""
    for s in re.split(r"(?<=[।?]) ", dig(p["a"])):
        if d and len(d) + len(s) > 158: break
        d += (" " if d else "") + s
    main = fixed(slug, main)
    return wrap(dig(q) + " | Each Dot", d, path, en, ld, f"https://i.ytimg.com/vi/{fid}/maxresdefault.jpg", main, "films") + (len(d), "race" if race else "voice", len(tx))
for s in F:
    r = film(s); print(s, r[0] // 1024, "KB desc", r[2], r[3], r[4], "| English:", sorted(set(r[1]) - {"Each Dot", "WhatsApp", "Facebook", "YouTube", "Instagram", "TikTok", "LinkedIn", "WhatsApp Channel", "English", "eachdotmedia@gmail.com", "© 2026 Each Dot"}))
STATE = {k: v for k, v in STATE.items() if k != "bn/" and (WEB / k / "index.html").exists()}; STATE_P.write_text(json.dumps(STATE, indent=1, sort_keys=True))
