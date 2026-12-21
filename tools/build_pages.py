#!/usr/bin/env python3
"""Build the Each Dot website: home, all films, one page per film (+ Markdown copy),
about, method, 404, sitemap, Atom feed, robots.txt, llms.txt and llms-full.txt.

Run:  python3 -I "Each Dot Brand/website/tools/build_pages.py"
Env:  EACHDOT_SITE=http://localhost:8776/  build for a local preview (do not commit that build)
      OFFLINE=1                            reuse the last YouTube answers (tools/yt-cache.json)

The site address comes from the CNAME file (https://<domain>/) or else the GitHub Pages URL.
A film gets a page only once YouTube shows it as public. Page text for each film
(question, short answer, key facts, sources) lives in tools/content.json.
"""
import datetime, hashlib, html, json, math, os, re, urllib.request
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
DOCS = WEB.parents[1]  # .../Documentry
CNAME = WEB / "CNAME"
SITE = os.environ.get("EACHDOT_SITE") or (
    f"https://{CNAME.read_text().strip()}/" if CNAME.exists() else "https://fekan2dev.github.io/eachdot/")
CHANNEL = "https://www.youtube.com/@eachdot"
SUBSCRIBE = CHANNEL + "?sub_confirmation=1"
PROFILES = [("YouTube", CHANNEL), ("Instagram", "https://www.instagram.com/each_dot"),
            ("Facebook", "https://www.facebook.com/eachdot"), ("TikTok", "https://www.tiktok.com/@eachdot"),
            ("LinkedIn", "https://www.linkedin.com/company/eachdot")]
SAME_AS = [CHANNEL, "https://www.youtube.com/channel/UCF82afU5wkcN83Y4m1rduUw"] + [u for _, u in PROFILES[1:]]
INTRO = "Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day."
NOT_US = "Each Dot is an independent explainer channel founded in November 2026. It is not affiliated with OpenAI's ChatGPT Dots, with apps or products named Dots or EachDot, or with the eachdot.com website."
TOPICS = ["History", "Cities", "Architecture", "Geography", "Population"]
SERIES = {"bangladesh-explained": ("Bangladesh, explained", "A parliament with no dome, a flag circle off-centre, a cloth like mist, a monastery under a hill: the design stories behind one country."),
          "data-races": ("The Data Races", "Cities, empires, religions, languages, clothes and air: who led, who caught up, and when, year by year.")}
LANGS = 9
esc = html.escape
TODAY = datetime.date.today().isoformat()


def ver(name):
    return hashlib.sha256((WEB / "assets" / name).read_bytes()).hexdigest()[:8]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def clean_title(t):
    return re.sub(r"\s*#\w+", "", t).strip()


def cut(text, n):
    """Shorten at a sentence end within n characters, else at a word."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= n:
        return text
    part = text[:n]
    m = list(re.finditer(r"[.!?](?=\s)", part))
    if m and m[-1].end() > n * 0.45:
        return part[:m[-1].end()]
    return part[:part.rfind(" ")].rstrip(",;:") + "…"


def mmss(s):
    return f"{s // 60}:{s % 60:02d}"


def nice_date(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%b %Y')}"


# ---------- YouTube ----------
CACHE = WEB / "tools/yt-cache.json"


def fetch(vid, cache):
    if os.environ.get("OFFLINE") and vid in cache:
        return cache[vid]
    req = urllib.request.Request("https://www.youtube.com/watch?v=" + vid + "&hl=en",
                                 headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
    s = None
    for _ in range(4):
        try:
            s = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
            break
        except Exception as e:
            print("  retry", vid, type(e).__name__)
    if s is None:
        raise SystemExit("YouTube did not answer for " + vid + "; nothing written")
    m = re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\});(?:var|</script>)", s)
    if not m:
        return None
    d = json.loads(m.group(1))
    if d.get("playabilityStatus", {}).get("status") != "OK":
        return None
    v, mf = d["videoDetails"], d["microformat"]["playerMicroformatRenderer"]
    if v.get("isPrivate") or mf.get("isUnlisted"):
        return None
    info = {"title": v["title"], "desc": v["shortDescription"], "secs": int(v["lengthSeconds"]),
            "date": mf.get("publishDate") or mf.get("uploadDate")}
    cache[vid] = info
    return info


def ts(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def chapters_of(desc):
    out = []
    for ln in desc.split("\n"):
        m = re.match(r"^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$", ln.strip())
        if m:
            out.append((ts(m.group(1)), m.group(1), m.group(2).strip()))
    return out


def read_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8").strip()):
        ln = block.strip().split("\n")
        if len(ln) < 3 or "-->" not in ln[1]:
            continue
        h, m, s = ln[1].split("-->")[0].strip().replace(",", ".").split(":")
        cues.append((int(h) * 3600 + int(m) * 60 + float(s), " ".join(x.strip() for x in ln[2:])))
    return cues


def transcript_parts(cues, chapters):
    """[(chapter title or None, paragraph text)] split at chapter starts."""
    bounds = [c[0] for c in chapters] or [0]
    parts, cur, idx = [], [], 0
    names = [c[2] for c in chapters] or [None]
    for t, text in cues:
        while idx + 1 < len(bounds) and t >= bounds[idx + 1]:
            parts.append((names[idx], bounds[idx], " ".join(cur)))
            cur, idx = [], idx + 1
        cur.append(text)
    parts.append((names[idx], bounds[idx], " ".join(cur)))
    return [p for p in parts if p[2]]


# ---------- little globe (static SVG) ----------
GLOBE = json.loads((WEB / "assets/globe.json").read_text())


def mini_globe(lat0, lon0, size=180):
    R, cx = size * 0.45, size / 2
    D = math.pi / 180
    out = [f'<svg viewBox="0 0 {size} {size}" role="img" aria-hidden="true">',
           f'<defs><radialGradient id="mg" cx="35%" cy="30%"><stop offset="0" stop-color="#16294A"/><stop offset="1" stop-color="#0B1424"/></radialGradient></defs>',
           f'<circle cx="{cx}" cy="{cx}" r="{R:.1f}" fill="url(#mg)" stroke="rgba(231,240,249,.2)"/>']
    dots = []
    for la, lo in GLOBE:
        p, l, p0 = la * D, (lo - lon0) * D, lat0 * D
        z = math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)
        if z <= 0:
            continue
        x = cx + R * math.cos(p) * math.sin(l)
        y = cx - R * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
        dots.append(f'<rect x="{x - .8:.1f}" y="{y - .8:.1f}" width="1.6" height="1.6" fill-opacity="{.3 + .7 * z:.2f}"/>')
    out.append('<g fill="#4E84DE">' + "".join(dots) + "</g>")
    out.append(f'<circle cx="{cx}" cy="{cx}" r="9" fill="none" stroke="#E7F0F9" stroke-width="1.5"/><circle cx="{cx}" cy="{cx}" r="4.5" fill="#FFD800"/></svg>')
    return "".join(out)


# ---------- page shell ----------
def head(title, desc, canonical, jsonld, image=None, og_type="website", extra=""):
    img = image or SITE + "assets/og-home.png"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="{SITE}assets/mark.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{SITE}assets/icon-512.png">
<link rel="alternate" type="application/atom+xml" title="Each Dot films" href="{SITE}feed.xml">
<link rel="preload" href="{SITE}assets/fonts/Poppins-800.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{SITE}assets/fonts/Poppins-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{SITE}assets/site.css?v={ver('site.css')}">
<meta name="theme-color" content="#0D1116">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Each Dot">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{img}">
{extra}<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>
<body class="v2">
<a class="skip" href="#main">Skip to content</a>
"""


def nav(active=""):
    def a(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f"""<nav class="top" aria-label="Main"><div class="wrap">
<a class="brand" href="{SITE}"><img src="{SITE}assets/mark.svg" alt="" width="32" height="32"><span>Each Dot<b>.</b></span></a>
<div class="links">{a(SITE + "films/", "Films", "films")}{a(SITE + "films/#data-races", "Data races", "races")}{a(SITE + "method/", "How we research", "method")}{a(SITE + "about/", "About", "about")}</div>
<div class="spacer"></div>
<a class="btn nav-cta" href="{SITE}films/" data-random>Random film</a>
<a class="btn y" href="{SUBSCRIBE}">Subscribe</a>
</div></nav>
"""


def footer(scripts=""):
    prof = "".join(f'<a href="{u}" rel="me">{n}</a>' for n, u in PROFILES)
    return f"""<footer class="site"><div class="wrap">
<div><a class="brand" href="{SITE}"><img src="{SITE}assets/mark.svg" alt="" width="28" height="28"><span>Each Dot<b>.</b></span></a>
<p>{INTRO}</p><p class="mono">Each dot, connected.</p></div>
<div><h4>Explore</h4><a href="{SITE}films/">All films</a><a href="{SITE}films/#data-races">Data races</a><a href="{SITE}films/#history">History</a><a href="{SITE}feed.xml">Feed (Atom)</a></div>
<div><h4>Trust</h4><a href="{SITE}about/">About us</a><a href="{SITE}method/">How we research</a><a href="{SITE}about/#corrections">Corrections</a><a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a></div>
<div><h4>Follow</h4>{prof}</div>
<div class="legal"><span>© {datetime.date.today().year} Each Dot</span><a href="{SITE}privacy.html">Privacy policy</a><a href="{SITE}terms.html">Terms of service</a></div>
</div></footer>
<script src="{SITE}assets/site.js?v={ver('site.js')}" defer></script>{scripts}
</body>
</html>
"""


def card(f, lazy=True):
    return f"""<a class="card" href="{f['url']}" data-topics="{' '.join(slugify(t) for t in f['topics'])} {slugify(f['format'])}s">
<div class="thumb"><img src="{f['thumb_hq']}" alt="" width="480" height="270"{' loading="lazy"' if lazy else ''}></div>
<h3>{esc(f['question'])}</h3>
<div class="meta"><span class="n">#{f['n']:02d}</span><span class="t">{esc(f['topics'][0])}</span><span>{esc(f['format'])}</span><span>{mmss(f['secs'])}</span></div></a>"""


def chip_last(q, words=2):
    w = q.split(" ")
    if len(w) <= words + 1:
        return esc(q)
    return esc(" ".join(w[:-words])) + ' <span class="chip">' + esc(" ".join(w[-words:])) + "</span>"


# ---------- schema ----------
def org():
    return {"@type": "Organization", "@id": SITE + "#org", "name": "Each Dot", "url": SITE,
            "logo": {"@type": "ImageObject", "url": SITE + "assets/icon-512.png", "width": 512, "height": 512},
            "email": "eachdotmedia@gmail.com", "slogan": "Each dot, connected.",
            "alternateName": ["EachDot", "Each Dot explainers"], "foundingDate": "2026-11",
            "description": INTRO + " Short explainer films and data races about history, cities, architecture, geography and population, told in maps, numbers and drawings, with every number sourced.",
            "disambiguatingDescription": "Independent explainer film channel founded in 2026. Not ChatGPT Dots, and not eachdot.com.",
            "publishingPrinciples": SITE + "method/", "correctionsPolicy": SITE + "about/#corrections",
            "knowsAbout": ["History", "Geography", "Architecture", "Cities", "Population", "Data visualization", "Bar chart race",
                           "Jatiya Sangsad Bhaban", "Louis Kahn", "Sundarbans", "Dhaka muslin", "Somapura Mahavihara",
                           "Bangladeshi taka", "Flag of Bangladesh", "Cycle rickshaw", "Air pollution", "Religion", "Languages", "Empires"],
            "sameAs": SAME_AS}


def website():
    return {"@type": "WebSite", "@id": SITE + "#site", "url": SITE, "name": "Each Dot",
            "alternateName": ["EachDot", "Each Dot films"], "inLanguage": "en", "publisher": {"@id": SITE + "#org"}}


# ---------- main ----------
def main():
    films = json.loads((WEB / "tools/films.json").read_text())
    content = json.loads((WEB / "tools/content.json").read_text())
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    state_p = WEB / "tools/state.json"
    state = json.loads(state_p.read_text()) if state_p.exists() else {}

    built = []
    for f in films:
        info = fetch(f["id"], cache)
        if not info:
            print("skip (not public yet):", f["slug"])
            continue
        c = content.get(f["slug"])
        if not c:
            raise SystemExit("no content.json entry for " + f["slug"])
        built.append({**f, **info, **c, "title": clean_title(info["title"]), "url": f"{SITE}films/{f['slug']}/",
                      "thumb": f"https://i.ytimg.com/vi/{f['id']}/maxresdefault.jpg",
                      "thumb_hq": f"https://i.ytimg.com/vi/{f['id']}/hqdefault.jpg",
                      "chapters": chapters_of(info["desc"])})
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    built.sort(key=lambda b: b["date"])
    for i, b in enumerate(built):
        b["n"] = i + 1
    newest = list(reversed(built))

    def changed(key, text):
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        old = state.get(key)
        if not old or old["h"] != h:
            state[key] = {"h": h, "modified": TODAY}
        return state[key]["modified"]

    # ----- film pages -----
    for b in built:
        url, fid = b["url"], b["id"]
        cues = read_srt(DOCS / b["srt"])
        parts = transcript_parts(cues, b["chapters"])
        modified = changed("film:" + b["slug"], json.dumps([b["question"], b["answer"], b["facts"], b["sources"], b["desc"], parts]))
        if modified < b["date"][:10]:
            modified = b["date"][:10]
        b["modified"] = modified
        same_series = [x for x in built if x.get("series") == b.get("series") and x is not b]
        nxt = [x for x in same_series if x["n"] > b["n"]][:1] or same_series[:1]
        rel = nxt + [x for x in newest if x is not b and x not in nxt and set(x["topics"]) & set(b["topics"])]
        rel += [x for x in newest if x is not b and x not in rel]
        rel = rel[:3]
        clips = []
        for i, (sec, label, name) in enumerate(b["chapters"]):
            end = b["chapters"][i + 1][0] if i + 1 < len(b["chapters"]) else b["secs"]
            clips.append({"@type": "Clip", "name": name, "startOffset": sec, "endOffset": end,
                          "url": f"https://www.youtube.com/watch?v={fid}&t={sec}s"})
        video = {"@type": "VideoObject", "@id": url + "#video", "name": b["title"], "description": b["answer"],
                 "thumbnailUrl": [b["thumb"], b["thumb_hq"]], "uploadDate": b["date"], "duration": f"PT{b['secs'] // 60}M{b['secs'] % 60}S",
                 "embedUrl": f"https://www.youtube-nocookie.com/embed/{fid}", "contentUrl": f"https://www.youtube.com/watch?v={fid}",
                 "url": f"https://www.youtube.com/watch?v={fid}", "inLanguage": "en", "isFamilyFriendly": True,
                 "publisher": {"@id": SITE + "#org"}, "creator": {"@id": SITE + "#org"},
                 "keywords": ", ".join(b["topics"] + [b["short_title"], b["format"]]),
                 "citation": [{"@type": "CreativeWork", "name": s["name"], **({"url": s["url"]} if s.get("url") else {})} for s in b["sources"]],
                 "transcript": " ".join(t for _, t in cues)}
        if clips:
            video["hasPart"] = clips
        ld = {"@context": "https://schema.org", "@graph": [
            org(), website(), video,
            {"@type": "WebPage", "@id": url, "url": url, "name": b["question"], "headline": b["question"],
             "description": b["answer"], "primaryImageOfPage": b["thumb"], "inLanguage": "en",
             "datePublished": b["date"][:10], "dateModified": modified,
             "mainEntity": {"@id": url + "#video"}, "isPartOf": {"@id": SITE + "#site"}, "publisher": {"@id": SITE + "#org"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Each Dot", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "Films", "item": SITE + "films/"},
                {"@type": "ListItem", "position": 3, "name": b["question"], "item": url}]}]}
        facts = "".join(f"<li><b>{esc(x['value'])}</b>{esc(x['label'])}</li>" for x in b["facts"])
        chap = "".join(f'<li><a class="mono" href="https://www.youtube.com/watch?v={fid}&amp;t={s}s">{esc(l)}</a><a href="#t{s}">{esc(n)}</a></li>'
                       for s, l, n in b["chapters"])
        tx = "".join((f'<h3 id="t{s}">{esc(n)}</h3>' if n else "") + f"<p>{esc(p)}</p>" for n, s, p in parts)
        srcs = "".join(f'<li>{"<a href=" + chr(34) + esc(s["url"]) + chr(34) + ">" + esc(s["name"]) + "</a>" if s.get("url") else esc(s["name"])}</li>' for s in b["sources"])
        cite = f'Each Dot ({b["date"][:4]}). &ldquo;{esc(b["question"])}&rdquo; Film #{b["n"]:02d}. {url}'
        where = ""
        if b.get("place"):
            pl = b["place"]
            where = f'<h2>Where it happens</h2><div class="where">{mini_globe(pl["lat"], pl["lon"])}<div><b>{esc(pl["name"])}</b><p class="mono">{abs(pl["lat"]):.2f}° {"N" if pl["lat"] >= 0 else "S"}, {abs(pl["lon"]):.2f}° {"E" if pl["lon"] >= 0 else "W"}</p></div></div>'
        q = ""
        if b.get("closing_question"):
            q = f'<div class="q"><span class="kicker">Question for you</span><p>{esc(b["closing_question"])}</p><a class="btn" href="https://www.youtube.com/watch?v={fid}">Answer on YouTube →</a></div>'
        main_html = f"""<main id="main" class="narrow fp" data-film="{b['slug']}">
<div class="crumb"><a href="{SITE}">Each Dot</a> / <a href="{SITE}films/">Films</a> / <a href="{SITE}films/#{slugify(b['topics'][0])}">{esc(b['topics'][0])}</a> / #{b['n']:02d}</div>
<h1>{esc(b['question'])}</h1>
<p class="sub">Film #{b['n']:02d} · &ldquo;{esc(b['title'])}&rdquo;</p>
<p class="updated">{mmss(b['secs'])} · {esc(b['format'])} · Published <time datetime="{b['date'][:10]}">{nice_date(b['date'])}</time>{' · Updated <time datetime="' + modified + '">' + nice_date(modified) + '</time>' if modified != b['date'][:10] else ''}</p>
<div class="answer"><span class="kicker">Short answer</span><p>{esc(b['answer'])}</p></div>
<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{fid}" title="{esc(b['title'])}" width="1280" height="720" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
<p class="yt-link"><a href="https://www.youtube.com/watch?v={fid}">Watch on YouTube</a> · subtitles in {LANGS} languages</p>
<h2>Key facts</h2><ul class="facts">{facts}</ul>
{'<h2>Chapters</h2><ul class="chap">' + chap + '</ul>' if chap else ''}
{where}
<h2>Full transcript</h2><div class="transcript">{tx}</div>
<h2>Sources</h2><ol class="src">{srcs}</ol>
<h2>How to cite this film</h2><div class="cite"><span id="cite">{cite}</span><button class="btn sm" type="button" data-copy="cite">Copy</button></div>
{q}
<h2>Next up</h2><div class="cards next">{''.join(card(x) for x in rel)}</div></main>
"""
        extra = (f'<meta property="og:video" content="https://www.youtube.com/watch?v={fid}">\n'
                 f'<link rel="preconnect" href="https://www.youtube-nocookie.com">\n<link rel="preconnect" href="https://i.ytimg.com">\n'
                 f'<link rel="alternate" type="text/markdown" href="{url}index.md">\n')
        out = WEB / "films" / b["slug"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(head(f"{b['question']} | Each Dot", cut(b["answer"], 158), url, ld, b["thumb"], "video.other", extra)
                                       + nav("films") + main_html + footer(), encoding="utf-8")
        md = [f"# {b['question']}", "", f"Each Dot film #{b['n']:02d}: \"{b['title']}\" ({mmss(b['secs'])}, published {b['date'][:10]}, updated {modified})",
              f"Video: https://www.youtube.com/watch?v={fid}", f"Page: {url}", "", "## Short answer", "", b["answer"], "", "## Key facts", ""]
        md += [f"- **{x['value']}**: {x['label']}" for x in b["facts"]]
        if b["chapters"]:
            md += ["", "## Chapters", ""] + [f"- {l} {n}" for _, l, n in b["chapters"]]
        md += ["", "## Transcript", ""]
        for n, s, p in parts:
            md += ([f"### {n}", ""] if n else []) + [p, ""]
        md += ["## Sources", ""] + [f"- [{s['name']}]({s['url']})" if s.get("url") else f"- {s['name']}" for s in b["sources"]]
        md += ["", "## How to cite", "", f"Each Dot ({b['date'][:4]}). \"{b['question']}\" Film #{b['n']:02d}. {url}", ""]
        b["md"] = "\n".join(md)
        (out / "index.md").write_text(b["md"], encoding="utf-8")
        print("built:", b["slug"])

    # ----- home -----
    latest = newest[0]
    pins, seen_place = [], {}
    for b in built:
        pl = b.get("place")
        if not pl:
            continue
        key = next((k for k in seen_place if abs(k[0] - pl["lat"]) < 1.2 and abs(k[1] - pl["lon"]) < 1.2), None)
        if key:
            seen_place[key].append(b)
        else:
            seen_place[(pl["lat"], pl["lon"])] = [b]
    place_items = []
    for (la, lo), group in seen_place.items():
        name = group[0]["place"]["name"] if len(group) == 1 else group[0]["place"]["name"].split(",")[-1].strip()
        name = "Dhaka" if len(group) > 1 and any("Dhaka" in g["place"]["name"] for g in group) else name
        label = name if len(group) == 1 else f"{name} · {len(group)} films"
        link = group[0]["url"] if len(group) == 1 else SITE + "films/#films"
        place_items.append(f'<li><span><a href="{link}">{esc(name)}</a> <span class="mono">{"· " + esc(group[0]["short_title"]) if len(group) == 1 else "· " + str(len(group)) + " films"}</span></span></li>')
        placed = next((c for c in pins if abs(c["lat"] - la) < 4 and abs(c["lon"] - lo) < 4), None)
        if placed:
            placed["films"] += group
        else:
            pins.append({"lat": la, "lon": lo, "films": list(group), "url": link})
    for c in pins:
        fs = c.pop("films")
        if len(fs) == 1:
            c["label"] = fs[0]["place"]["name"]
        else:
            region = "Bangladesh" if all(x.get("series") == "bangladesh-explained" for x in fs) else fs[0]["place"]["name"]
            c["label"], c["url"] = f"{region} · {len(fs)} films", SITE + "films/#films"
    races = [b for b in built if b.get("series") == "data-races"]
    bd = [b for b in built if b.get("series") == "bangladesh-explained"]

    def serie(key, items):
        name, blurb = SERIES[key]
        dots = "".join(f'<a href="{x["url"]}" data-slug="{x["slug"]}" title="#{x["n"]:02d} {esc(x["short_title"])}" aria-label="Film #{x["n"]:02d}: {esc(x["short_title"])}"></a>' for x in items)
        return f"""<div class="serie" id="{key}"><div class="kicker">Series · {len(items)} films</div><h3>{name}</h3><p>{blurb}</p>
<div class="dots" data-series>{dots}<span data-count>{len(items)} films</span></div></div>"""

    home_main = f"""<main id="main">
<header class="hero grid-bg"><div class="wrap"><div>
<h1 class="site-h1"><b>Each Dot</b>: short explainer films on history, cities and data</h1>
<div class="kicker"><span class="n">#{latest['n']:02d}</span> · Newest film · {esc(latest['topics'][0])} · {mmss(latest['secs'])}</div>
<h2>{chip_last(latest['question'])}</h2>
<p class="lead">{esc(latest['answer'])}</p>
<div class="actions"><a class="btn y" href="{latest['url']}">▶ Watch the film</a><a class="btn" href="{SITE}films/">See all {len(built)} films</a></div></div>
<a class="hero-media" href="{latest['url']}" aria-label="Watch: {esc(latest['question'])}"><div class="thumb"><img src="{latest['thumb']}" alt="" width="1280" height="720" fetchpriority="high"><span class="play"><i></i></span></div></a></div></header>
<div class="wrap stats"><div><b>{len(built)}</b><span>Films</span></div><div><b>{LANGS}</b><span>Subtitle languages</span></div><div><b>{len(races)}</b><span>Data races</span></div><div><b>{sum(len(b['sources']) for b in built)}</b><span>Sources cited</span></div></div>
<section class="block wrap"><div class="sec-head"><h2>Start with a question</h2><a href="{SITE}films/">All {len(built)} films →</a></div>
<div class="cards">{''.join(card(x) for x in newest[:6])}</div></section>
<section class="block wrap"><div class="sec-head"><h2>Watch a series</h2></div><div class="series">{serie('data-races', races)}{serie('bangladesh-explained', bd)}</div></section>
<section class="block wrap"><div class="globe-row"><div class="globe-box"><canvas class="globe" data-src="{SITE}assets/globe.json" data-pins='{esc(json.dumps(pins))}' aria-label="Globe showing where Each Dot films happen" role="img"></canvas></div>
<div><div class="kicker">Where our films happen</div><h2>Each dot, on the map</h2><p>Drag the globe to turn it. Every yellow dot is a place one of our films explains; the data races cover the whole world.</p>
<ul class="places">{''.join(place_items)}</ul><a class="btn" href="{SITE}films/">Browse all films →</a></div></div></section>
<div class="wrap"><div class="follow"><div><h2>Get every new film.</h2><p>One new question, answered in maps, numbers and drawings. New films come out on YouTube first.</p></div>
<div class="actions"><a class="btn dark" href="{SUBSCRIBE}">Subscribe on YouTube</a><a class="btn" href="{PROFILES[1][1]}">Instagram</a><a class="btn" href="{PROFILES[3][1]}">TikTok</a></div></div></div>
</main>
"""
    home_ld = {"@context": "https://schema.org", "@graph": [org(), website(),
        {"@type": "CollectionPage", "@id": SITE + "#home", "url": SITE, "name": "Each Dot: short explainer films on history, cities and data",
         "isPartOf": {"@id": SITE + "#site"}, "about": {"@id": SITE + "#org"}, "dateModified": max(b["modified"] for b in built),
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": b["url"], "name": b["question"]} for i, b in enumerate(newest)]}}]}
    home_desc = INTRO + " Short explainer films in maps, numbers and drawings, each with a short answer, key facts, transcript and sources."
    (WEB / "index.html").write_text(head("Each Dot: short explainer films on history, cities and data", cut(home_desc, 160), SITE, home_ld)
                                    + nav() + home_main + footer(f'\n<script src="{SITE}assets/globe.js?v={ver("globe.js")}" defer></script>'), encoding="utf-8")

    # ----- all films -----
    chips = '<button class="on" data-filter="all">All</button>' + "".join(
        f'<button data-filter="{slugify(t)}">{t}</button>' for t in TOPICS if any(t in b["topics"] for b in built))
    chips += '<button data-filter="data-races">Data races</button><button data-filter="films">Films</button>'
    films_main = f"""<main id="main" class="wrap" style="padding-top:44px">
<div class="crumb"><a href="{SITE}">Each Dot</a> / Films</div>
<h1 style="font-size:clamp(34px,4.4vw,48px);font-weight:800;margin:14px 0 10px">All films</h1>
<p class="lead" style="margin:0 0 28px;max-width:720px">{len(built)} films so far, each answering one question. Pick a topic, or press Random film.</p>
<div class="filters mono" role="group" aria-label="Filter films">{chips}</div>
<div class="cards" data-grid>{''.join(card(x) for x in newest)}</div></main>
"""
    films_ld = {"@context": "https://schema.org", "@graph": [org(), website(),
        {"@type": "CollectionPage", "@id": SITE + "films/", "url": SITE + "films/", "name": "All Each Dot films", "isPartOf": {"@id": SITE + "#site"},
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": b["url"], "name": b["question"]} for i, b in enumerate(newest)]}}]}
    (WEB / "films").mkdir(exist_ok=True)
    (WEB / "films/index.html").write_text(head("All films | Each Dot", f"All {len(built)} Each Dot explainer films on history, cities, architecture, geography and population, with short answers, transcripts and sources.",
                                               SITE + "films/", films_ld) + nav("films") + films_main + footer(), encoding="utf-8")

    # ----- about / method / 404 -----
    prose_pages(built, state)

    # ----- machine files -----
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">',
          f"<url><loc>{SITE}</loc><lastmod>{max(b['modified'] for b in built)}</lastmod></url>",
          f"<url><loc>{SITE}films/</loc><lastmod>{max(b['modified'] for b in built)}</lastmod></url>"]
    for p in ("about/", "method/"):
        sm.append(f"<url><loc>{SITE}{p}</loc><lastmod>{state['page:' + p]['modified']}</lastmod></url>")
    for b in built:
        sm.append(f"""<url><loc>{b['url']}</loc><lastmod>{b['modified']}</lastmod><video:video>
<video:thumbnail_loc>{b['thumb']}</video:thumbnail_loc><video:title>{esc(b['title'])}</video:title>
<video:description>{esc(b['answer'])}</video:description><video:player_loc>https://www.youtube-nocookie.com/embed/{b['id']}</video:player_loc>
<video:duration>{b['secs']}</video:duration><video:publication_date>{b['date']}</video:publication_date></video:video></url>""")
    sm.append("</urlset>")
    (WEB / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")

    feed = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
            "<title>Each Dot</title>", f"<subtitle>{esc(INTRO)}</subtitle>", f'<link href="{SITE}feed.xml" rel="self"/>', f'<link href="{SITE}"/>',
            f"<id>{SITE}</id>", f"<updated>{max(b['modified'] for b in built)}T00:00:00Z</updated>", "<author><name>Each Dot</name></author>"]
    for b in newest:
        feed.append(f"""<entry><title>{esc(b['question'])}</title><link href="{b['url']}"/><id>{b['url']}</id>
<published>{b['date']}</published><updated>{b['modified']}T00:00:00Z</updated>
<summary>{esc(b['answer'])}</summary><category term="{esc(b['topics'][0])}"/></entry>""")
    feed.append("</feed>")
    (WEB / "feed.xml").write_text("\n".join(feed), encoding="utf-8")

    (WEB / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")

    llms = ["# Each Dot", "", f"> {INTRO} Short explainer films and data races about history, cities, architecture, geography and population, told in maps, numbers and drawings. Every number is checked against a named source. Each film page has a short answer, key facts, chapters, the full transcript and the sources.", "",
            NOT_US, "", f"Website: {SITE}", f"YouTube: {CHANNEL}", "Contact: eachdotmedia@gmail.com", "",
            f"Full text of every film page in one file: {SITE}llms-full.txt", ""]
    for key, (name, _) in SERIES.items():
        llms.append(f"## {name}")
        llms += [f"- [{b['question']}]({b['url']}index.md): {cut(b['answer'], 220)}" for b in newest if b.get("series") == key]
        llms.append("")
    llms += ["## About", f"- [About Each Dot]({SITE}about/): who we are, what we are not, corrections policy and contact",
             f"- [How we research]({SITE}method/): how a film goes from question to sourced answer", "",
             "## Official profiles"] + [f"- {n}: {u}" for n, u in PROFILES] + [""]
    (WEB / "llms.txt").write_text("\n".join(llms), encoding="utf-8")
    full = ["# Each Dot: full text of every film page", "", INTRO, "", NOT_US, "", f"Website: {SITE}", ""]
    for b in newest:
        full += ["---", "", b["md"]]
    (WEB / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    key = "e4c3d1a9b7f24c58a6d0e2f1b3c5d7e9"
    (WEB / f"{key}.txt").write_text(key, encoding="utf-8")
    state_p.write_text(json.dumps(state, indent=1, sort_keys=True))
    print(f"done: {len(built)} film pages for {SITE}")


def prose_pages(built, st):
    n_src = sum(len(b["sources"]) for b in built)
    about = f"""<main id="main" class="narrow prose">
<div class="crumb"><a href="{SITE}">Each Dot</a> / About</div>
<h1>About Each Dot</h1>
<p class="lead">{INTRO}</p>
<p>We make short explainer films and data races. Each one starts with a single question, such as why a parliament has no dome or which city is the biggest in the world, and answers it with maps, numbers and drawings. Every number in a film is checked against a named source, and every film page here carries the short answer, the key facts, the full transcript and the list of sources.</p>
<h2>What Each Dot is not</h2>
<p>{NOT_US}</p>
<h2>What we cover</h2>
<p>History, cities, architecture, geography and population. So far that means {len(built)} films: a series on the design stories of Bangladesh, and a series of data races that follow cities, empires, religions, languages, clothing exports and air quality over time.</p>
<h2 id="corrections">Corrections</h2>
<p>If we get something wrong, we want to know. Email <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a> with the film and the source that disagrees. When a correction changes a film page, the page shows a new "Updated" date and the change is noted on it. A film already on YouTube is corrected in its description and pinned comment.</p>
<h2>Using our films and charts</h2>
<p>You are welcome to quote our short answers and link to our films. Please credit "Each Dot" and link to the film page. Every film page has a "How to cite this film" box.</p>
<h2>Contact</h2>
<p>Email <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a>. You can also find us on {", ".join(f'<a href="{u}" rel="me">{n}</a>' for n, u in PROFILES)}.</p>
</main>
"""
    method = f"""<main id="main" class="narrow prose">
<div class="crumb"><a href="{SITE}">Each Dot</a> / How we research</div>
<h1>How we research a film</h1>
<p class="lead">Every Each Dot film goes from one question to one sourced answer. Across our {len(built)} films we cite {n_src} sources on the film pages, and more in our working notes.</p>
<ol class="steps">
<li><div><b>Start with a question</b>One question a curious person would actually ask, such as "Why is the circle on Bangladesh's flag off-centre?", and the surprising fact that answers it.</div></li>
<li><div><b>Find the primary source</b>Laws, census and United Nations data, museum and archive records, official specifications. Encyclopedias help us find these; they are not where we stop.</div></li>
<li><div><b>Grade every number</b>Each fact is logged with its source. A number we cannot confirm is left out of the film and listed in our notes as "could not confirm". We do not guess.</div></li>
<li><div><b>Draw it accurately</b>Maps come from real map data (Natural Earth and OpenStreetMap) with true proportions. Historical subjects are shown with real archival images. Charts start at zero unless they say otherwise.</div></li>
<li><div><b>Show our work</b>Each film page lists its sources, shows the full transcript and gives the date it was published and last updated.</div></li>
<li><div><b>Fix what is wrong</b>Corrections are welcome and are dated on the page. See our <a href="{SITE}about/#corrections">corrections policy</a>.</div></li>
</ol>
<h2>Where our data comes from</h2>
<p>Our data races use published datasets, such as United Nations population estimates and trade statistics, and say which edition and which years they cover on the film page. Where sources disagree, the film says so and shows both.</p>
</main>
"""
    for slug, title, desc, body in (("about/", "About Each Dot", "Who makes Each Dot, what we are and are not, our corrections policy and how to reach us. " + INTRO, about),
                                    ("method/", "How we research | Each Dot", "How an Each Dot film goes from one question to a sourced answer: primary sources, graded numbers, accurate maps and dated corrections.", method)):
        h = hashlib.sha256(body.encode()).hexdigest()[:16]
        key = "page:" + slug
        if st.get(key, {}).get("h") != h:
            st[key] = {"h": h, "modified": TODAY}
        ld = {"@context": "https://schema.org", "@graph": [org(), website(),
              {"@type": "AboutPage" if slug == "about/" else "WebPage", "@id": SITE + slug, "url": SITE + slug, "name": title,
               "dateModified": st[key]["modified"], "isPartOf": {"@id": SITE + "#site"}, "about": {"@id": SITE + "#org"}}]}
        (WEB / slug).mkdir(exist_ok=True)
        (WEB / slug / "index.html").write_text(head(title, cut(desc, 160), SITE + slug, ld) + nav(slug.strip("/")) + body + footer(), encoding="utf-8")
    nf = f"""<main id="main" class="narrow prose"><h1>This dot isn't connected.</h1>
<p class="lead">The page you asked for isn't here. It may have moved.</p>
<div class="actions"><a class="btn y" href="{SITE}films/">See all films</a><a class="btn" href="{SITE}">Go home</a></div></main>
"""
    (WEB / "404.html").write_text(head("Page not found | Each Dot", "This page isn't here.", SITE + "404.html", {"@context": "https://schema.org", "@type": "WebPage", "name": "Not found"})
                                  .replace('<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">', '<meta name="robots" content="noindex">')
                                  + nav() + nf + footer(), encoding="utf-8")


if __name__ == "__main__":
    main()
