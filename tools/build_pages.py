#!/usr/bin/env python3
"""Build the Each Dot website: home, all films, one page per film (+ Markdown copy),
about, method, 404, sitemap, Atom feed, robots.txt, llms.txt and llms-full.txt.

Run:  python3 -I "Each Dot Brand/website/tools/build_pages.py"
Env:  EACHDOT_SITE=http://localhost:8776/  build for a local preview (do not commit that build)
      OFFLINE=1                            reuse the last YouTube answers (tools/yt-cache.json)

The site address comes from the CNAME file (https://<domain>/) or else the GitHub Pages URL.
A film gets a page only once YouTube shows it as public. Page text for each film
(question, short answer, key facts, sources) lives in tools/content.json.
Every film there needs "genres": all the subjects it covers, main one first. The Films page buttons, the tags on
each film page and the search all come from that list. A genre gets a button once two films have it.
"""
import datetime, hashlib, html, json, math, os, re, subprocess, sys, time, urllib.request
from urllib.parse import quote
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
SAME_AS = [CHANNEL, "https://www.youtube.com/channel/UCF82afU5wkcN83Y4m1rduUw"] + [u for _, u in PROFILES[1:]] + ["https://www.crunchbase.com/organization/each-dot"]
INTRO = "Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day."
NOT_US = "Each Dot is an independent explainer channel founded in November 2026. It is not affiliated with OpenAI's ChatGPT Dots, with apps or products named Dots or EachDot, or with the eachdot.com website."
TOPICS = ["History", "Cities", "Architecture", "Geography", "Population"]
CATEGORIES = [("History", ["Archaeology", "Empires", "Nations", "Craft & trade"]), ("Architecture & cities", ["Buildings", "Cities", "Transport"]),
              ("Nature", ["Forests & rivers", "Air & health"]), ("People & culture", ["Religion", "Languages"]), ("Design & money", ["Flags", "Money", "Trade"])]
SERIES = {"bangladesh-explained": ("Bangladesh, explained", "A parliament with no dome, a flag circle off-centre, a cloth like mist, a monastery under a hill: the design stories behind one country."),
          "data-races": ("The Data Races", "Cities, empires, religions, languages, clothes and air: who led, who caught up, and when, year by year.")}
SUB_LANGS = 9
WHATSAPP = "https://whatsapp.com/channel/0029VbEYF15BPzjWvTL9L82x"
# Join links shown after a download.
COMMUNITY = [("WhatsApp Channel", WHATSAPP), ("Facebook", "https://www.facebook.com/eachdot"), ("YouTube", "https://www.youtube.com/@eachdot?sub_confirmation=1")]
# Email list (Kit). The sign-up box and its CSP entry appear only when this is set to the Kit form's
# subscribe address, e.g. https://app.kit.com/forms/1234567/subscriptions . EACHDOT_NEWSLETTER overrides it for a preview.
NEWSLETTER_ACTION = os.environ.get("EACHDOT_NEWSLETTER") or "https://app.kit.com/forms/10366976/subscriptions"
# Visitor counting (GoatCounter, no cookies; assets/count.js). Script and CSP entry appear only when this is set
# to the account's address, e.g. https://eachdot.goatcounter.com/count . EACHDOT_COUNTER overrides it for a preview.
COUNTER = os.environ.get("EACHDOT_COUNTER") or "https://eachdot.goatcounter.com/count"
COUNTER_ORIGIN = " " + COUNTER if COUNTER else ""
# Heatmaps (Microsoft Clarity, cookies denied for everyone; assets/clarity.js). Off while this is empty.
# If this is ever emptied, take the Heatmaps section out of privacy.html too. c.bing.com is left out of the CSP on purpose.
CLARITY = os.environ.get("EACHDOT_CLARITY") or "101jj2t71nl"
CLARITY_ORIGIN = " https://*.clarity.ms" if CLARITY else ""
# The Journey of a Dot, our promo film: its YouTube id, once public. The home page's main button plays it. Empty = no button.
# The silent scenes behind the headline are assets/promo/journey-*.mp4, cut from the same film where no words are on screen.
JOURNEY = os.environ.get("EACHDOT_JOURNEY", "o1MLe0VkUic")
SEARCH_INDEX = "[]"
GENRE_SLUGS = set()
SHORTS_BY_FILM = {}
esc = html.escape
TODAY = datetime.date.today().isoformat()


def ver(name):
    return hashlib.sha256((WEB / "assets" / name).read_bytes()).hexdigest()[:8]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def clean_title(t):
    return re.sub(r"\s*#\w+", "", t).strip()


def cut(text, n, floor=0.45):
    """Shorten at a sentence end within n characters, else at a word."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= n:
        return text
    part = text[:n]
    m = list(re.finditer(r"(?<!\bNo)[.!?](?=\s)", part))
    if m and m[-1].end() > n * floor:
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
    """One video's public details, or None. YouTube sometimes gives one bad answer for a public film,
    so a film seen as public before is asked again before it is dropped from the site."""
    for n in range(6 if vid in cache else 1):
        if n:
            print("  asking again:", vid)
            time.sleep(2)
        info = fetch_once(vid, cache)
        if info:
            return info
    return None


def fetch_once(vid, cache):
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
            "date": mf.get("publishDate") or mf.get("uploadDate"), "views": int(v.get("viewCount") or 0)}
    cache[vid] = info
    return info


def fetch_channel(cache):
    """Channel totals (views, subscribers) from the public About page; reused offline."""
    if os.environ.get("OFFLINE") and "_channel" in cache:
        return cache["_channel"]
    try:
        req = urllib.request.Request(CHANNEL + "/about?hl=en", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
        s = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
        def num(k):   # "28,411 views" or "1.2K subscribers"
            m = re.search(r'"' + k + r'":"([0-9][0-9,.]*)\s*([KMB]?)', s)
            return round(float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)])
        cache["_channel"] = {"views": num("viewCountText"), "subs": num("subscriberCountText"), "date": TODAY}
    except Exception as e:
        print("  channel totals not read:", type(e).__name__)
    return cache.get("_channel")


def short_num(n):
    return f"{n / 1e6:.1f}M".replace(".0M", "M") if n >= 1e6 else f"{n / 1e3:.1f}K".replace(".0K", "K") if n >= 1e3 else str(n)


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
        lines = [x.strip() for x in ln[2:]]
        if cues and cues[-1][1] == lines[0] and lines[0].startswith("("):  # an on-screen caption that stays up for the next line is written once
            lines = lines[1:]
        if lines:
            cues.append((int(h) * 3600 + int(m) * 60 + float(s), " ".join(lines)))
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
    for i in range(len(parts) - 1):  # a sentence cut by a chapter mark moves whole to the next chapter, as on the Bangla pages
        m = re.match(r"(?s)(.*[.?!:)][\"”’']?) +([^.?!]+)$", parts[i][2])
        if m and (m[2].endswith(",") or parts[i + 1][2][:1].islower()):
            parts[i] = (*parts[i][:2], m[1])
            parts[i + 1] = (*parts[i + 1][:2], (m[2] + " " + parts[i + 1][2]).strip())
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
def globe_file(lat, lon):
    """The small globe on a film page, saved once as a picture so 200 KB of dots is not repeated inside every page."""
    name = f"{lat:.2f}_{lon:.2f}.svg"
    (WEB / "assets/globes").mkdir(exist_ok=True)
    (WEB / "assets/globes" / name).write_text(mini_globe(lat, lon).replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace(' role="img" aria-hidden="true"', ""), encoding="utf-8")
    return f'<img src="{SITE}assets/globes/{name}" alt="" width="180" height="180" loading="lazy">'


LANGS = {"bn": "বাংলা", "hi": "हिन्दी", "ur": "اردو"}  # the languages the whole site can be read in, besides English
LANG_LABEL = {"en": "Change language", "bn": "ভাষা পরিবর্তন করুন", "hi": "भाषा बदलें", "ur": "زبان بدلیں"}
HAS_FILM = {k: set() for k in LANGS}  # films whose page exists in that language; filled in main()
TWINS = {}  # language -> address of this same page; head() sets it, nav() and footer() use it


def twins_of(url):
    """Every page has a twin under /bn/, /hi/ and /ur/, except a film whose text is not translated yet."""
    p = url[len(SITE):]; first = p.split("/")[0]
    if first in LANGS:
        p = p[len(first) + 1:]
    slug = p.split("/")[1] if p.startswith("films/") and p != "films/" else ""
    return {k: f"{SITE}{k}/{p}" for k in LANGS if not slug or slug in HAS_FILM[k]}


def film_langs():
    """Fill HAS_FILM for Hindi and Urdu: a film counts when its question and short answer are translated."""
    content = json.loads((WEB / "tools/content.json").read_text())
    for k in LANGS:
        f = WEB / f"tools/langs/{k}.json"
        if f.exists():
            said = json.loads(f.read_text())
            HAS_FILM[k].update(s for s, c in content.items() if norm_en(c["question"]) in said and norm_en(c["answer"]) in said)


def twin_attrs(tw):
    return "".join(f' data-{k}="{u}"' for k, u in tw.items())


def head(title, desc, canonical, jsonld, image=None, og_type="website", extra=""):
    global TWINS
    TWINS = twins_of(canonical)
    own = canonical[len(SITE):].split("/")[0] in LANGS  # a page that is itself a translation
    en_url = SITE + canonical[len(SITE):].split("/", 1)[1] if own else canonical
    lang = f'<script src="{SITE}assets/lang.js?v={ver("lang.js")}"' + ("" if own else twin_attrs(TWINS)) + "></script>\n"
    if TWINS:
        extra = hreflang(en_url, TWINS) + extra
    img = image or SITE + "assets/og-home.png"
    FORM_ORIGIN = (" " + re.match(r"https://[^/]+", NEWSLETTER_ACTION).group(0)) if NEWSLETTER_ACTION.startswith("https://") else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'wasm-unsafe-eval'{CLARITY_ORIGIN}; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://i.ytimg.com{CLARITY_ORIGIN}; font-src 'self'; connect-src 'self' blob: data: https://app.kit.com{COUNTER_ORIGIN}{CLARITY_ORIGIN}; media-src 'self' blob:; frame-src https://www.youtube-nocookie.com https://www.youtube.com; object-src 'none'; base-uri 'self'; form-action 'self'{FORM_ORIGIN}; upgrade-insecure-requests">
<meta name="viewport" content="width=device-width, initial-scale=1">
{lang}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="{SITE}assets/mark.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{SITE}assets/icon-512.png">
<link rel="alternate" type="application/atom+xml" title="Each Dot films" href="{SITE}feed.xml">
<link rel="describedby" type="text/plain" href="{SITE}llms.txt">
<link rel="preload" href="{SITE}assets/fonts/Poppins-800.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{SITE}assets/fonts/Poppins-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{SITE}assets/site.css?v={ver('site.css')}">
<meta name="theme-color" content="#0D1116">
<meta name="msvalidate.01" content="EDC5F24C97507216107E9E3C024EDB0F">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Each Dot">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="{1280 if image else 1200}">
<meta property="og:image:height" content="{720 if image else 630}">
<meta property="og:image:alt" content="{esc(title)}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img}">
{extra}<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>
<body class="v2">
<a class="skip" href="#main">Skip to content</a>
"""


def hreflang(en, tw):
    return "".join(f'<link rel="alternate" hreflang="{k}" href="{u}">\n' for k, u in [("en", en), *tw.items(), ("x-default", en)])


def lang_links(en, tw, lang="en", cur=""):
    """The same page in every language it exists in; the one on screen comes first and is not a link (or is left out)."""
    rows = [("en", "English", en)] + [(k, LANGS[k], u) for k, u in tw.items()]
    return "".join(f'<b aria-current="true" lang="{k}">{n}</b>' for k, n, u in rows if k == lang and cur) + "".join(f'<a href="{u}" lang="{k}" hreflang="{k}">{n}</a>' for k, n, u in rows if k != lang)


def lang_menu(en=None, lang="en", tw=None):
    """The language button in the top bar."""
    rows = lang_links(en or SITE, tw if tw is not None else (TWINS or twins_of(SITE)), lang, "1")
    return (f'<details class="lang-menu"><summary aria-label="{LANG_LABEL[lang]}"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3.5 6 3.5 9s-.5 6-3.5 9c-3-3-3.5-6-3.5-9s.5-6 3.5-9z"/></svg>'
            f'<span>{LANGS.get(lang, "EN")}</span><svg class="chev" viewBox="0 0 12 12" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 4l4 4 4-4"/></svg></summary><div class="lang-list">{rows}</div></details>')


def norm_en(s):
    return re.sub(r"\s+", " ", s.replace("\u00a0", " ")).strip()


def nav(active="", other=None, lang="en"):
    def a(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f"""<nav class="top" aria-label="Main"><div class="wrap">
<a class="brand" href="{SITE}"><img src="{SITE}assets/mark.svg" alt="" width="32" height="32"><span>Each Dot<b>.</b></span></a>
<div class="links">{a(SITE + "films/", "Films", "films")}{a(SITE + "facts/", "Facts", "facts")}{a(SITE + "carousels/", "Free PDFs", "carousels")}{a(SITE + "method/", "How we research", "method")}{a(SITE + "about/", "About", "about")}</div>
<div class="spacer"></div>
<button class="nav-search" type="button" data-search aria-label="Search films"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="M20 20l-4-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span>Search</span><kbd>/</kbd></button>
{lang_menu(other, lang)}
<a class="btn nav-cta" href="{SITE}films/" data-random>Random film</a>
<a class="btn y" href="{SUBSCRIBE}">Subscribe</a>
</div></nav>
<div class="read-bar" aria-hidden="true"></div>
"""


def signup():
    if not NEWSLETTER_ACTION:
        return ""
    return f"""<section class="wrap signup-wrap" aria-labelledby="su-h"><div class="signup">
<div><span class="kicker">Free downloads</span><h2 id="su-h">Every carousel, plus the sources behind every film.</h2>
<p>Enter your email to download all our carousels as PDFs. Then one email for each new film, with its sources and a fact we cut. No spam. Unsubscribe any time.</p></div>
<form class="su-form" data-clarity-mask="true" action="{esc(NEWSLETTER_ACTION)}" method="post">
<label class="vh" for="su-email">Email address</label>
<div class="su-row"><input id="su-email" type="email" name="email_address" required autocomplete="email" placeholder="Your email address"><button class="btn y" type="submit">Get the downloads</button></div>
<p class="fine">Your address is used only for these emails. <a href="{SITE}privacy.html#email">Privacy policy</a></p>
</form></div></section>
"""


def footer(scripts="", en=None, lang="en"):
    prof = "".join(f'<a href="{u}" rel="me">{n}</a>' for n, u in PROFILES + [("WhatsApp Channel", WHATSAPP)])
    counter = f'<script src="{SITE}assets/count.js?v={ver("count.js")}" data-to="{esc(COUNTER)}" defer></script>\n' if COUNTER else ""
    if CLARITY:
        counter += f'<script src="{SITE}assets/clarity.js?v={ver("clarity.js")}" data-id="{esc(CLARITY)}" defer></script>\n'
    return signup() + f"""<footer class="site"><div class="wrap">
<div><a class="brand" href="{SITE}"><img src="{SITE}assets/mark.svg" alt="" width="28" height="28"><span>Each Dot<b>.</b></span></a>
<p>{INTRO}</p><p class="mono">Each dot, connected.</p></div>
<div><h4>Explore</h4><a href="{SITE}films/">All films</a>{"".join(f'<a href="{SITE}topics/{t["slug"]}/">{esc(t["name"])}</a>' for t in TOPICS)}<a href="{SITE}carousels/">Free carousels</a></div>
<div><h4>Trust</h4><a href="{SITE}about/">About us</a><a href="{SITE}method/">How we research</a><a href="{SITE}about/#corrections">Corrections</a><a href="{SITE}press/">Press and teachers</a><a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a></div>
<div><h4>Follow</h4>{prof}</div>
<div class="legal"><span>© {datetime.date.today().year} Each Dot</span><a href="{SITE}privacy.html">Privacy policy</a><a href="{SITE}terms.html">Terms of service</a><span class="foot-lang">{lang_links(en or SITE, TWINS or twins_of(SITE), lang)}</span></div>
</div></footer>
<script type="application/json" id="ed-index">{SEARCH_INDEX}</script>
{counter}<script src="{SITE}assets/site.js?v={ver('site.js')}" defer></script>{scripts}
</body>
</html>
"""


TOPICS = []  # filled from tools/topics.json


def genre_slugs(c):
    """Filter words for a card: its genres, plus the old category names so earlier links (films/#buildings) still work.
    An old name that is now also a genre is left out, so a genre never shows a film that lacks the tag."""
    old = [slugify(c["category"]), slugify(c["sub"]), slugify(c["format"]) + "s", c.get("series") or ""]
    return " ".join([slugify(g) for g in c["genres"]] + [o for o in old if o and o not in GENRE_SLUGS])


def genre_tags(b):
    return '<div class="genres"><span class="mono" id="genres-l">Genres</span><ul aria-labelledby="genres-l">' + "".join(
        f'<li><a href="{SITE}films/#{slugify(g)}">{esc(g)}</a></li>' for g in b["genres"]) + "</ul></div>"


def genre_buttons(cards, first=10):
    """All, the ten genres with most films, then the rest behind "More genres". A one-film genre has no button of its
    own; it appears only when someone arrives from that film's tag."""
    n = {}
    for c in cards:
        for g in c["genres"]:
            n[g] = n.get(g, 0) + 1
    order = sorted(n, key=lambda g: (-n[g], g))
    main = [g for g in order if n[g] > 1]
    out = '<button class="on" data-filter="all" aria-pressed="true">All</button>'
    for i, g in enumerate(main + [g for g in order if n[g] == 1]):
        extra = " data-single hidden" if n[g] == 1 else " data-extra hidden" if i >= first else ""
        out += f'<button data-filter="{slugify(g)}" aria-pressed="false"{extra}>{esc(g)} <span>{n[g]}</span></button>'
    if len(main) > first:
        out += f'<button class="more-genres" type="button" data-more="{len(main) - first}" aria-expanded="false">+ {len(main) - first} more genres</button>'
    return out


def card(f, lazy=True, big=False):
    img = f["thumb"] if big else f["thumb_hq"]
    return f"""<a class="card{' big' if big else ''}" href="{f['url']}" data-topics="{genre_slugs(f)}">
<div class="thumb"><img src="{img}" alt="" width="{1280 if big else 480}" height="{720 if big else 270}"{' loading="lazy"' if lazy else ''}>{'<span class="play"><i></i></span>' if big else ''}</div>{tag(f['date'])}
<h3>{esc(f['question'])}</h3>
<div class="meta"><span class="t">{esc(f['genres'][0])}</span><span><time datetime="{f['date'][:10]}">{nice_date(f['date'])}</time></span><span>{mmss(f['secs'])}</span></div></a>"""


def chip_last(q, words=2):
    w = q.split(" ")
    if len(w) <= words + 1:
        return esc(q)
    return esc(" ".join(w[:-words])) + ' <span class="chip">' + esc(" ".join(w[-words:])) + "</span>"


# ---------- release tags ----------
def tag(at, cls="tag", held=False):
    """The yellow tag on a film or Short: Coming soon, then Out now for 2 days, New until day 7, then nothing.
    site.js works it out again from data-at in the visitor's browser, so it changes on time without a rebuild.
    held = the release time has passed but YouTube is not public yet, so it stays on Coming soon."""
    t = datetime.datetime.fromisoformat(at.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    age = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 86400
    if age >= 7:
        return ""
    word = "Coming soon" if age < 0 or held else "Out now" if age < 2 else "New"
    return f'<span class="{cls}" data-tag{" data-held" if held else ""} data-at="{esc(at)}">{word}</span>'


def when(at):
    t = datetime.datetime.fromisoformat(at)
    return f"{t:%a} {t.day} {t:%b}, {t.hour % 12 or 12}:{t:%M} {'pm' if t.hour > 11 else 'am'} Dhaka\u00a0time"


def upcoming(cache):
    """Dated films and Shorts from tools/upcoming.json. They sit among the normal cards, not in their own section.
    state: soon = not out yet, held = late, out = public on YouTube."""
    p = WEB / "tools/upcoming.json"
    items = json.loads(p.read_text(encoding="utf-8"))["items"] if p.exists() else []
    now = datetime.datetime.now(datetime.timezone.utc)
    for x in items:
        if now < datetime.datetime.fromisoformat(x["at"]):
            x["state"] = "soon"
        else:
            info = fetch(x["id"], cache) or cache.get(x["id"])
            x["state"] = "out" if info else "held"
            x["views"] = (info or {}).get("views", 0)
    return sorted(items, key=lambda y: y["at"])


def soon_attrs(x):
    path = "watch?v=" if x["kind"] == "film" else "shorts/"
    return (f'type="button" data-soon data-at="{x["at"]}" data-title="{esc(x["title"])}" data-blurb="{esc(x["blurb"])}" '
            f'data-href="https://www.youtube.com/{path}{x["id"]}"' + (" data-held" if x["state"] == "held" else ""))


def soon_when(x):
    return "Very soon" if x["state"] == "held" else f'<time datetime="{x["at"]}">{when(x["at"])}</time>'


def soon_film(x):
    return f"""<button class="card soon-card" {soon_attrs(x)} data-topics="{x.get('topics', '')}">
<span class="thumb"><img src="{SITE}assets/soon/{x['img']}" alt="" width="480" height="270"></span>{tag(x['at'], held=x['state'] == 'held')}
<span class="ct">{esc(x['title'])}</span>
<span class="meta"><span data-when>{soon_when(x)}</span></span></button>"""


def soon_short(x):
    return f"""<button class="short soon-card tall" {soon_attrs(x)}><span class="sthumb"><img src="{SITE}assets/soon/{x['img']}" alt="" width="405" height="720"></span>{tag(x['at'], held=x['state'] == 'held')}<span>{esc(x['title'])}</span><span class="when" data-when>{soon_when(x)}</span></button>"""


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

    TOPICS[:] = json.loads((WEB / "tools/topics.json").read_text(encoding="utf-8"))
    GENRE_SLUGS.update(slugify(g) for c in content.values() for g in c.get("genres", []))
    for f in films:
        if f["slug"] in content and not content[f["slug"]].get("genres"):
            raise SystemExit("no genres in content.json for " + f["slug"])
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
    global SEARCH_INDEX, SHORTS_BY_FILM
    shorts = json.loads((WEB / "tools/shorts.json").read_text()) if (WEB / "tools/shorts.json").exists() else []
    for x in shorts:
        x["views"] = (fetch(x["id"], cache) or {}).get("views", 0)
    ups = upcoming(cache)
    by_id = {f["id"]: content[f["slug"]] for f in films if f["slug"] in content}
    for x in ups:  # an announced film uses its own genres from content.json
        if x["id"] in by_id:
            x["genres"] = by_id[x["id"]]["genres"]
            x["topics"] = genre_slugs(by_id[x["id"]])
    CHAN = fetch_channel(cache)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    SHORTS_BY_FILM = {x["film"]: x for x in reversed(shorts)}  # first listed wins: Part 1
    for i, b in enumerate(built):
        b["n"] = i + 1
    SEARCH_INDEX = json.dumps([{"q": b["question"], "u": b["url"], "t": " · ".join(b["genres"]), "f": b["format"], "n": b["n"], "k": b["short_title"]} for b in built], ensure_ascii=False).replace("</", "<\\/")
    newest = list(reversed(built))

    def changed(key, text):
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        old = state.get(key)
        if not old or old["h"] != h:
            state[key] = {"h": h, "modified": TODAY}
        return state[key]["modified"]

    # ----- Bangla pages (tools/bangla) -----
    subprocess.run([sys.executable, "-I", str(WEB / "tools/bangla/build_bn.py")], check=True, env={**os.environ, "EACHDOT_SITE": SITE})
    bn_state = json.loads((WEB / "tools/bangla/state.json").read_text())
    HAS_FILM["bn"].update(k.split("/")[2] for k in bn_state if k.startswith("bn/films/"))
    film_langs()

    # ----- film pages -----
    for b in built:
        url, fid = b["url"], b["id"]
        cues = read_srt(DOCS / b["srt"])
        parts = transcript_parts(cues, b["chapters"])
        modified = changed("film:" + b["slug"], json.dumps([b["question"], b["answer"], b["facts"], b["sources"], b["desc"], parts, b.get("qa"), b.get("table")]))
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
                          "url": f"{url}?t={sec}"})
        video = {"@type": "VideoObject", "@id": url + "#video", "name": b["title"], "description": b["answer"],
                 "thumbnailUrl": [b["thumb"], b["thumb_hq"]], "uploadDate": b["date"], "duration": f"PT{b['secs'] // 60}M{b['secs'] % 60}S",
                 "embedUrl": f"https://www.youtube-nocookie.com/embed/{fid}", "contentUrl": f"https://www.youtube.com/watch?v={fid}",
                 "url": url, "sameAs": f"https://www.youtube.com/watch?v={fid}", "inLanguage": "en", "isFamilyFriendly": True,
                 "publisher": {"@id": SITE + "#org"}, "creator": {"@id": SITE + "#org"},
                 "genre": b["genres"],
                 "keywords": ", ".join(list(dict.fromkeys(b["genres"] + b["topics"])) + [b["short_title"], b["format"]]),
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
        ct = next((t for t in TOPICS if b["slug"] in t["films"]), None)
        if ct:
            crumbs = ld["@graph"][4]["itemListElement"]
            crumbs.insert(2, {"@type": "ListItem", "position": 3, "name": ct["name"], "item": f"{SITE}topics/{ct['slug']}/"})
            crumbs[3]["position"] = 4
        if b.get("about"):
            things = [{"@type": "Thing", "name": a["name"], "sameAs": ["https://en.wikipedia.org/wiki/" + a["wiki"], "https://www.wikidata.org/wiki/" + a["q"]]} for a in b["about"]]
            video["about"] = things
            ld["@graph"][3]["about"] = things
        if b.get("table", {}).get("csv"):
            t_ = b["table"]
            ld["@graph"].append({"@type": "Dataset", "@id": url + "#data", "name": t_["dataset"], "description": t_["dataset_desc"], "url": url + "#data",
                                 "license": t_["license"], "temporalCoverage": t_["coverage"], "isAccessibleForFree": True, "creator": {"@id": SITE + "#org"},
                                 "dateModified": modified, "isBasedOn": [s["url"] for s in b["sources"] if s.get("url")][:3],
                                 "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + "data/" + t_["csv"]}]})
        facts = "".join(f"<li><b>{esc(x['value'])}</b>{esc(x['label'])}</li>" for x in b["facts"])
        tids = {s for n, s, p in parts if n}
        chap = "".join(f'<li><a class="mono" href="https://www.youtube.com/watch?v={fid}&amp;t={s}s">{esc(l)}</a><a href="{"#t%d" % s if s in tids else "https://www.youtube.com/watch?v=%s&amp;t=%ds" % (fid, s)}">{esc(n)}</a></li>'
                       for s, l, n in b["chapters"])
        tx = "".join((f'<h3 id="t{s}">{esc(n)}</h3>' if n else "") + f"<p>{esc(p)}</p>" for n, s, p in parts)
        srcs = "".join(f'<li>{"<a href=" + chr(34) + esc(s["url"]) + chr(34) + ">" + esc(s["name"]) + "</a>" if s.get("url") else esc(s["name"])}</li>' for s in b["sources"])
        cite = f'Each Dot ({b["date"][:4]}). &ldquo;{esc(b["question"])}&rdquo; {url}'
        sh = SHORTS_BY_FILM.get(b["slug"])
        short_html = (f'<a class="short-link" href="https://www.youtube.com/shorts/{sh["id"]}"><img src="https://i.ytimg.com/vi/{sh["id"]}/hqdefault.jpg" alt="" width="64" height="114" loading="lazy">'
                      f'<span><span class="kicker">In a hurry?</span><b>Watch the Short</b><span class="muted">{esc(sh["title"])}</span></span><span class="arrow">→</span></a>') if sh else ""
        where = ""
        if b.get("place"):
            pl = b["place"]
            where = f'<h2>Where it happens</h2><div class="where">{globe_file(pl["lat"], pl["lon"])}<div><b>{esc(pl["name"])}</b><p class="mono">{abs(pl["lat"]):.2f}° {"N" if pl["lat"] >= 0 else "S"}, {abs(pl["lon"]):.2f}° {"E" if pl["lon"] >= 0 else "W"}</p></div></div>'
        qa_html = ('<h2>Quick answers</h2><div class="qa">' + "".join(f'<h3 id="{slugify(x["q"])}">{esc(x["q"])}</h3><p>{esc(x["a"])}</p>' for x in b["qa"]) + "</div>") if b.get("qa") else ""
        tb, table_html = b.get("table"), ""
        if tb:
            unit = lambda c: re.sub(r"(?<=\d) (?=(M|B|BCE)\b)", "\u00a0", esc(c))  # never leave a unit alone on a line
            cols = "".join(f'<th scope="col">{esc(h)}</th>' for h in tb["head"])
            body = "".join("<tr>" + "".join((f'<th scope="row">{esc(c)}</th>' if i == 0 else f"<td>{unit(c)}</td>") for i, c in enumerate(row)) + "</tr>" for row in tb["rows"])
            csv_link = f' <a href="{SITE}data/{tb["csv"]}" download>Download the data (CSV)</a>' if tb.get("csv") else ""
            table_html = (f'<h2 id="data">{esc(tb["title"])}</h2><div class="tbl" tabindex="0" role="region" aria-label="{esc(tb["title"])}"><table><thead><tr>{cols}</tr></thead><tbody>{body}</tbody></table></div>'
                          f'<p class="tbl-note">{esc(tb["note"])}{csv_link}</p>')
        q = ""
        if b.get("closing_question"):
            q = f'<div class="q"><span class="kicker">Question for you</span><p>{esc(b["closing_question"])}</p><a class="btn" data-external href="https://www.youtube.com/watch?v={fid}" target="_blank" rel="noopener">Answer on YouTube →</a></div>'
        crumb_t = next((t for t in TOPICS if b["slug"] in t["films"]), None)
        mine = [t for t in TOPICS if b["slug"] in t["films"]]
        part_of = ('<h2>More on this topic</h2><ul class="topic-links">' + "".join(f'<li><a href="{SITE}topics/{t["slug"]}/">{esc(t["name"])}</a><span>{len(t["films"])} films and a sourced {"timeline" if "timeline" in t["table_title"] else "table"}</span></li>' for t in mine) + "</ul>") if mine else ""
        embed = esc(f'<iframe src="https://www.youtube-nocookie.com/embed/{fid}" title="{b["title"]}" width="560" height="315" style="border:0" allowfullscreen></iframe><p>Film: <a href="{url}">{b["question"]}</a> by Each Dot</p>')
        main_html = f"""<main id="main" class="narrow fp" data-film="{b['slug']}">
<div class="crumb"><a href="{SITE}">Each Dot</a> / <a href="{SITE}films/">Films</a> / {f'<a href="{SITE}topics/{crumb_t["slug"]}/">{esc(crumb_t["name"])}</a>' if crumb_t else f'<a href="{SITE}films/#{slugify(b["genres"][0])}">{esc(b["genres"][0])}</a>'}</div>
{f'<div class="langs">{lang_links(url, twins_of(url), "en", "1")}</div>' if twins_of(url) else ""}
<h1>{esc(b['question'])}</h1>
<p class="sub">&ldquo;{esc(b['title'])}&rdquo;</p>
<p class="updated">{mmss(b['secs'])} · {esc(b['format'])} · Published <time datetime="{b['date'][:10]}">{nice_date(b['date'])}</time>{' · Updated <time datetime="' + modified + '">' + nice_date(modified) + '</time>' if modified != b['date'][:10] else ''}</p>
{genre_tags(b)}
<div class="answer"><span class="kicker">Short answer</span><p>{esc(b['answer'])}</p></div>
<div class="video lite" data-yt="{fid}" data-title="{esc(b['title'])}"><img src="https://i.ytimg.com/vi_webp/{fid}/sddefault.webp" srcset="https://i.ytimg.com/vi_webp/{fid}/sddefault.webp 640w, https://i.ytimg.com/vi_webp/{fid}/maxresdefault.webp 1280w" sizes="(max-width:820px) 320px, 760px" alt="Film cover: {esc(b['title'])}" width="1280" height="720" fetchpriority="high"><a class="lite-play" href="https://www.youtube.com/watch?v={fid}" aria-label="Play the film: {esc(b['title'])}"><i></i></a></div>
<noscript><iframe src="https://www.youtube-nocookie.com/embed/{fid}" title="{esc(b['title'])}" width="1280" height="720" style="width:100%;height:auto;aspect-ratio:16/9;border:0" allowfullscreen></iframe></noscript>
<div class="share-row"><span class="mono">Share</span><button class="pill" type="button" data-share="{url}">Copy link</button><a class="pill" href="https://wa.me/?text={quote(b['question'] + ' ' + url)}">WhatsApp</a><a class="pill" href="https://x.com/intent/post?text={quote(b['question'])}&amp;url={quote(url)}">X</a><a class="pill" href="https://www.facebook.com/sharer/sharer.php?u={quote(url)}">Facebook</a><a class="pill" href="https://www.linkedin.com/sharing/share-offsite/?url={quote(url)}">LinkedIn</a><span class="spacer"></span><a class="yt-out" href="https://www.youtube.com/watch?v={fid}">Watch on YouTube ↗</a></div>
{short_html}
<h2>Key facts</h2><ul class="facts">{facts}</ul>
{table_html}
{qa_html}
{'<h2>Chapters</h2><ul class="chap">' + chap + '</ul>' if chap else ''}
{where}
<h2>Full transcript</h2><div class="transcript">{tx}</div>
<h2>Sources</h2><ol class="src">{srcs}</ol>
<h2>How to cite this film</h2><div class="cite"><span id="cite">{cite}</span><button class="btn sm" type="button" data-copy="cite">Copy</button></div>
<h2>Put this film on your site</h2><p class="embed-note">Free for articles, blogs and classrooms. Copy the code and paste it into your page.</p><div class="cite"><span id="embed" class="mono">{embed}</span><button class="btn sm" type="button" data-copy="embed">Copy</button></div>
{q}
{part_of}
<h2>Next up</h2><div class="cards next">{''.join(card(x) for x in rel)}</div></main>
"""
        extra = (f'<meta property="og:video" content="https://www.youtube.com/watch?v={fid}">\n'
                 f'<link rel="preconnect" href="https://www.youtube-nocookie.com">\n<link rel="preconnect" href="https://i.ytimg.com">\n'
                 f'<link rel="alternate" type="text/markdown" href="{url}index.md">\n')
        out = WEB / "films" / b["slug"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(head(f"{b['question']} | Each Dot", cut(b["answer"], 158, .7), url, ld, b["thumb"], "video.other", extra)
                                       + nav("films") + main_html + footer(), encoding="utf-8")
        md = [f"# {b['question']}", "", f"Each Dot film: \"{b['title']}\" ({mmss(b['secs'])}, published {b['date'][:10]}, updated {modified})",
              f"Video: https://www.youtube.com/watch?v={fid}", f"Page: {url}", f"Genres: {', '.join(b['genres'])}", "", "## Short answer", "", b["answer"], "", "## Key facts", ""]
        md += [f"- **{x['value']}**: {x['label']}" for x in b["facts"]]
        if tb:
            md += ["", "## " + tb["title"], "", "| " + " | ".join(tb["head"]) + " |", "|" + " --- |" * len(tb["head"])]
            md += ["| " + " | ".join(row) + " |" for row in tb["rows"]] + ["", tb["note"]]
            if tb.get("csv"):
                md += ["", f"Data file: {SITE}data/{tb['csv']}"]
        if b.get("qa"):
            md += ["", "## Quick answers"]
            for x in b["qa"]:
                md += ["", "### " + x["q"], "", x["a"]]
        if b["chapters"]:
            md += ["", "## Chapters", ""] + [f"- {l} {n}" for _, l, n in b["chapters"]]
        md += ["", "## Transcript", ""]
        for n, s, p in parts:
            md += ([f"### {n}", ""] if n else []) + [p, ""]
        md += ["## Sources", ""] + [f"- [{s['name']}]({s['url']})" if s.get("url") else f"- {s['name']}" for s in b["sources"]]
        md += ["", "## How to cite", "", f"Each Dot ({b['date'][:4]}). \"{b['question']}\" {url}", ""]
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
    geo = json.loads((WEB / "tools/countries.json").read_text())
    fidx = {b["slug"]: i for i, b in enumerate(newest)}
    gpins = {"f": [{"q": b["short_title"], "u": b["url"]} for b in newest], "c": []}
    for iso, cdat in geo["c"].items():
        fl = sorted({fidx[s_] for s_, isos in geo["films"].items() if iso in isos and s_ in fidx})
        if fl:
            gpins["c"].append({"n": cdat["name"], "lat": cdat["lat"], "lon": cdat["lon"], "f": fl})
    gpins["c"].sort(key=lambda x: len(x["f"]))
    races = [b for b in built if b.get("series") == "data-races"]
    bd = [b for b in built if b.get("series") == "bangladesh-explained"]

    def serie(key, items):
        name, blurb = SERIES[key]
        dots = "".join(f'<a href="{x["url"]}" data-slug="{x["slug"]}" title="{esc(x["short_title"])}" aria-label="{esc(x["short_title"])}"></a>' for x in items)
        return f"""<div class="serie" id="{key}"><div class="kicker">Series · {len(items)} films</div><h3>{name}</h3><p>{blurb}</p>
<div class="dots" data-series>{dots}<span data-count>{len(items)} films</span></div></div>"""

    races_sorted = sorted(races, key=lambda x: x["n"]); bd_sorted = sorted(bd, key=lambda x: x["n"])
    def serie2(key, items):
        name, blurb = SERIES[key]
        dots = "".join(f'<a href="{x["url"]}" data-slug="{x["slug"]}" title="{esc(x["short_title"])}" aria-label="{esc(x["short_title"])}"></a>' for x in items)
        mosaic = "".join(f'<img src="{x["thumb_hq"]}" alt="" loading="lazy" width="480" height="270">' for x in items[-4:])
        rows = "".join(f'<li><a href="{x["url"]}"><span class="mono">{esc(x["genres"][0])}</span>{esc(x["question"])}</a></li>' for x in items)
        return f"""<div class="serie2 reveal" id="{key}"><div class="mosaic" aria-hidden="true">{mosaic}</div><div class="serie2-body">
<div class="kicker">Series · {len(items)} films</div><h3>{name}</h3><p>{blurb}</p>
<div class="dots" data-series>{dots}<span data-count>{len(items)} films</span></div>
<ol class="serie-list">{rows}</ol><a class="btn" href="{items[0]["url"]}">Start with the first film →</a></div></div>"""
    ticker_items = []
    for x in newest:
        for fct in x["facts"][:2]:
            ticker_items.append(f'<a href="{x["url"]}"><b>{esc(fct["value"])}</b><span>{esc(fct["label"])}</span></a>')
    ticker = "".join(ticker_items)
    guess_slugs = ["bangladesh-flag-circle-off-centre", "biggest-cities-in-the-world-1950-2035", "dhaka-muslin-history"]
    guesses = [x for s_ in guess_slugs for x in built if x["slug"] == s_]
    def first_sentence(t):
        m = re.match(r"(.+?[.!?])(\s|$)", t)
        return m.group(1) if m else t
    guess_html = "".join(f"""<details class="guess reveal"><summary><span class="kicker">Guess first · {esc(x['genres'][0])}</span><span class="gq">{esc(x['question'])}</span><span class="tap">Tap to reveal the answer</span></summary>
<div class="ga"><p>{esc(first_sentence(x['answer']))}</p><a href="{x['url']}">Watch the film →</a></div></details>""" for x in guesses)
    _dl = json.loads((WEB / "tools/downloads.json").read_text(encoding="utf-8"))
    dl_home_html = "".join(f'<a class="dlh" href="{SITE}carousels/#{x["key"]}"><img src="{SITE}downloads/{x["cover"]}" alt="" width="480" height="600" loading="lazy"><span>{esc(x["title"])}</span><b>Download free PDF</b></a>' for x in reversed(_dl))
    # Shorts: coming soon first, then this week's releases, then by views. Films: coming soon ones lead the film cards.
    def short_card(x):
        t = tag(x["at"]) if x.get("at") else ""
        views = f'<span class="views mono">{short_num(x["views"])} views</span>' if not t and x.get("views", 0) >= 1000 else ""
        return f"""<a class="short" href="https://www.youtube.com/shorts/{x['id']}"><div class="sthumb"><img src="https://i.ytimg.com/vi_webp/{x['id']}/maxresdefault.webp" alt="" loading="lazy" width="405" height="720"><span class="play sm"><i></i></span></div>{views}{t}<span>{esc(x['title'])}</span></a>"""
    up_shorts = [x for x in ups if x["kind"] == "short"]
    out_shorts = [x for x in up_shorts if x["state"] == "out"]
    fresh = [x for x in reversed(out_shorts) if tag(x["at"])]
    out_ids = {x["id"] for x in out_shorts}
    rest = sorted([x for x in shorts if x["id"] not in out_ids] + [x for x in out_shorts if x not in fresh], key=lambda y: -y.get("views", 0))
    shorts_html = "".join(soon_short(x) for x in up_shorts if x["state"] != "out") + "".join(short_card(x) for x in fresh + rest)
    have = {x["id"] for x in built}
    soon_films = "".join(soon_film(x) for x in ups if x["kind"] == "film" and x["id"] not in have)
    n_soon = soon_films.count("data-soon ")
    n_src = sum(len(x['sources']) for x in built)
    by_slug = {x["slug"]: x for x in built}
    MODELS = [
        ("sangsad", "Jatiya Sangsad Bhaban", "Louis Kahn's parliament in Dhaka: concrete walls with a white marble band every five feet.", "bangladesh-parliament-louis-kahn",
         [("Sangsad Bhaban", "", {"files": ["sangsad.glb"], "dir": [0.62, 0.5, 0.62], "m": 0.8})]),
        ("rickshaw", "Rickshaw and jinrikisha", "Dhaka's painted cycle rickshaw, and the hand-pulled jinrikisha it grew from.", "dhaka-rickshaw-history",
         [("Rickshaw", "Dhaka cycle rickshaw, in rickshaw art", {"files": ["rickshaw_paint.glb"], "dir": [0.78, 0.22, 0.6], "m": 0.95}),
          ("Jinrikisha", "Hand-pulled jinrikisha: two wheels, two shafts", {"files": ["jinrikisha.glb"], "dir": [0.78, 0.24, 0.62], "m": 0.86})]),
        ("paharpur", "Paharpur central temple", "The temple as it stands today, and three proposals for the top it lost.", "paharpur-somapura-mahavihara",
         [("Today", "The ruin as it stands today", {"files": ["paharpur_ruin.glb"], "dir": [0.66, 0.42, 0.66], "m": 0.8, "group": "pah"}),
          ("Stupa", "Stupa dome · Option A · Prudence Myer, 1969", {"files": ["paharpur_base.glb", "paharpur_top_stupa.glb"], "dir": [0.66, 0.42, 0.66], "m": 0.8, "group": "pah"}),
          ("Shikhara", "Shikhara tower · Option B · Naqi et al., 1999", {"files": ["paharpur_base.glb", "paharpur_top_shikhara.glb"], "dir": [0.66, 0.42, 0.66], "m": 0.8, "group": "pah"}),
          ("Five spires", "Five spires · Option C · Reza, 2012", {"files": ["paharpur_base.glb", "paharpur_top_pancharatna.glb"], "dir": [0.66, 0.42, 0.66], "m": 0.8, "group": "pah"})]),
    ]
    lab_items = ""
    for i, (key, name, desc, slug, variants) in enumerate(MODELS):
        f = by_slug.get(slug)
        vs = [{"label": l, "cap": c, "view": v} for l, c, v in variants]
        link = f'<a class="lab-film" href="{f["url"]}">Watch the film →</a>' if f else ""
        lab_items += (f'<li><button type="button" data-model="{key}" data-name="{esc(name)}" data-variants=\'{esc(json.dumps(vs))}\' aria-pressed="{"true" if i == 0 else "false"}">'
                      f'<span class="mono n">{i + 1:02d}</span><span class="lab-t"><b>{esc(name)}</b><small>{esc(desc)}</small></span></button>{link}</li>')
    lab_html = f"""<section class="block wrap" id="models"><div class="sec-head reveal"><span class="kicker">02 · Built in 3D</span><h2>Turn the things we explain</h2><p class="sec-sub">The models from our films, rebuilt from plans and photos. Tap to load, then drag to look around.</p></div>
<div class="lab reveal" data-lab><div class="lab-stage" data-base="{SITE}assets/3d/models/" data-viewer="{SITE}assets/3d/viewer.js?v={ver('3d/viewer.js')}">
<img class="lab-poster" src="{SITE}assets/3d/poster.webp" alt="Jatiya Sangsad Bhaban, Louis Kahn's parliament in Dhaka, as a 3D model" width="1200" height="900" loading="lazy">
<canvas aria-label="3D model of the selected object. Drag to turn it."></canvas>
<button type="button" class="lab-go" data-lab-go><span class="play"><i></i></span><span><b>Turn it in 3D</b><small class="mono">Loads {round(sum((WEB / "assets/3d" / x).stat().st_size for x in ("viewer.js", "models/sangsad.glb", "models/sangsad_concrete.webp")) / 1e6, 1)} MB</small></span></button>
<div class="lab-top"><span><span class="lab-name" data-lab-name>{esc(MODELS[0][1])}</span><span class="lab-cap mono" data-lab-cap></span></span><span class="mono">Drag to turn</span></div>
<div class="seg" data-seg role="group" aria-label="Versions" hidden></div>
<div class="lab-status mono"></div></div>
<div class="lab-side"><ol class="lab-list">{lab_items}</ol></div></div></section>
"""
    journey_btn = f'<a class="btn y lg" href="https://www.youtube.com/watch?v={JOURNEY}" aria-label="The Journey of a Dot">▶ Watch the journey</a>' if JOURNEY else ""
    home_main = f"""<main id="main">
<header class="hero2 hero-film"><div class="hf-media"><video data-hero muted loop playsinline preload="none" width="1280" height="720" aria-hidden="true" tabindex="-1" data-wide="{SITE}assets/promo/journey-wide.mp4?v={ver('promo/journey-wide.mp4')}" data-tall="{SITE}assets/promo/journey-tall.mp4?v={ver('promo/journey-tall.mp4')}"></video><button class="hf-pause" type="button" data-hero-toggle hidden></button></div><div class="wrap hero2-grid">
<div class="hero2-text">
<h1 class="site-h1"><b>Each Dot</b>: short explainer films on history, cities and data</h1>
<p class="display">Each dot, <span class="chip">connected.</span></p>
<p class="lead">{INTRO} One question per film, answered in maps, numbers and drawings, with every number sourced.</p>
<div class="actions">{journey_btn}<a class="btn{'' if JOURNEY else ' y'} lg" href="{latest['url']}">▶ Watch the newest film</a></div>
<ul class="pills">{'<li><b>' + short_num(CHAN['views']) + '</b> views on YouTube</li><li><b>' + short_num(CHAN['subs']) + '</b> subscribers</li>' if CHAN else ''}<li><b>{len(built)}</b> films</li><li><b>{SUB_LANGS}</b> languages</li></ul>
</div></div></header>
<div class="ticker" aria-label="Numbers from our films"><a class="ticker-all mono" href="{SITE}facts/">All facts →</a><div class="ticker-track">{ticker}{ticker.replace('<a ', '<a aria-hidden="true" tabindex="-1" ')}</div></div>
<section class="block wrap globe-sec" id="globe"><div class="hero2-grid"><div class="hero2-text reveal"><div class="sec-head"><span class="kicker">Around the world</span><h2>Find a film on the globe</h2></div><p class="lead">Every yellow dot is a country in our films. Tap one to see its films.</p><div class="actions"><a class="btn lg" href="{SITE}films/" data-random>Surprise me</a></div></div>
<div class="hero2-globe"><div class="globe-box"><canvas class="globe" data-src="{SITE}assets/globe.json" data-pins='{esc(json.dumps(gpins, ensure_ascii=False, separators=(",", ":")))}' aria-label="Globe with the {len(gpins["c"])} countries our films cover. Tap a country to see its films." role="img"></canvas><span class="globe-hint mono">Drag · tap a country</span></div>
<a class="float-card" href="{latest['url']}"><img src="{latest['thumb_hq']}" alt="" width="160" height="90"><span><span class="kicker">{tag(latest['date'], "new")} {nice_date(latest['date'])} · {mmss(latest['secs'])}</span><b>{esc(latest['question'])}</b></span></a>
</div></div></section>
<section class="block wrap reveal"><div class="sec-head"><span class="kicker">01 · Latest</span><h2>Start with a question</h2><a href="{SITE}films/">All {len(built)} films →</a></div>
<a class="feature" href="{newest[0]['url']}"><div class="thumb"><img src="https://i.ytimg.com/vi_webp/{newest[0]['id']}/sddefault.webp" srcset="https://i.ytimg.com/vi_webp/{newest[0]['id']}/sddefault.webp 640w, https://i.ytimg.com/vi_webp/{newest[0]['id']}/maxresdefault.webp 1280w" sizes="(max-width:820px) 320px, 560px" alt="" width="1280" height="720"><span class="play"><i></i></span></div>
<div class="feature-t"><div class="kicker">{tag(newest[0]['date'], "new")} {esc(newest[0]['genres'][0])} · {nice_date(newest[0]['date'])} · {mmss(newest[0]['secs'])}</div><h3>{esc(newest[0]['question'])}</h3><p>{esc(cut(newest[0]['answer'], 190))}</p><span class="btn y">▶ Watch the film</span></div></a>
<div class="cards four">{soon_films}{''.join(card(x) for x in newest[1:max(1, 5 - n_soon)])}</div></section>
{lab_html}
<section class="block wrap"><div class="sec-head reveal"><span class="kicker">03 · Play</span><h2>Guess first, then watch</h2></div><div class="guesses">{guess_html}</div></section>
<section class="block wrap reveal"><div class="sec-head"><span class="kicker">04 · In a minute</span><h2>Shorts</h2><div class="arrows"><button type="button" class="arr" data-scroll="-1" aria-label="Previous Shorts">←</button><button type="button" class="arr" data-scroll="1" aria-label="More Shorts">→</button></div></div>
<div class="shorts" data-shorts tabindex="0" aria-label="Shorts, scroll sideways">{shorts_html}</div><a class="more" href="{CHANNEL}/shorts">All Shorts on YouTube ↗</a></section>
<section class="block wrap" id="downloads"><div class="sec-head reveal"><span class="kicker">05 · Free downloads</span><h2>Take the carousels with you</h2><a href="{SITE}carousels/">All free PDFs →</a></div>
<p class="dlh-lead">Every carousel from our films as a free PDF. Tap one, and it is yours in seconds.</p>
<div class="dlh-row" tabindex="0" aria-label="Free carousels, scroll sideways">{dl_home_html}</div></section>
<section class="block wrap"><div class="sec-head reveal"><span class="kicker">06 · Binge</span><h2>Watch a series</h2></div><div class="series2">{serie2('data-races', races_sorted)}{serie2('bangladesh-explained', bd_sorted)}</div></section>
<section class="block wrap"><div class="sec-head reveal"><span class="kicker">07 · Trust</span><h2>Why people trust a dot</h2></div>
<div class="why">
<div class="w reveal"><b>{n_src}</b><span>sources linked on our film pages. Every number is checked against a named source.</span><a href="{SITE}method/">How we research →</a></div>
<div class="w reveal"><b>{SUB_LANGS}</b><span>subtitle languages, from Bangla and Hindi to Arabic, Spanish and Turkish.</span></div>
<div class="w reveal"><b>{len(built)}/{len(built)}</b><span>films with a short answer, key facts and a full transcript on this site.</span><a href="{SITE}films/">Browse films →</a></div>
<div class="w reveal"><b>0</b><span>paywalls, ads or cookies. Spot a mistake? We fix it and date the change.</span><a href="{SITE}about/#corrections">Corrections →</a></div>
</div></section>
<div class="wrap reveal"><div class="follow"><div><span class="kicker">Don't miss a dot</span><h2>Get every new film.</h2><p>One new question, answered in maps, numbers and drawings. New films come out on YouTube first.</p></div>
<div class="actions"><a class="btn dark lg" href="{SUBSCRIBE}">Subscribe on YouTube</a><a class="btn" href="{PROFILES[1][1]}">Instagram</a><a class="btn" href="{PROFILES[3][1]}">TikTok</a></div></div></div>
</main>
"""
    home_ld = {"@context": "https://schema.org", "@graph": [org(), website(),
        {"@type": "CollectionPage", "@id": SITE + "#home", "url": SITE, "name": "Each Dot: short explainer films on history, cities and data",
         "isPartOf": {"@id": SITE + "#site"}, "about": {"@id": SITE + "#org"}, "dateModified": max(b["modified"] for b in built),
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": b["url"], "name": b["question"]} for i, b in enumerate(newest)]}}]}
    home_desc = INTRO + " Short explainer films in maps, numbers and drawings, each with a short answer, key facts, transcript and sources."
    (WEB / "index.html").write_text(head("Each Dot: short explainer films on history, cities and data", cut(home_desc, 160, .7), SITE, home_ld)
                                    + nav() + home_main + footer(f'\n<script src="{SITE}assets/globe.js?v={ver("globe.js")}" defer></script>'), encoding="utf-8")

    # ----- all films -----
    chips = genre_buttons(built + [x for x in ups if x["kind"] == "film" and x["id"] not in have and x.get("genres")])
    films_main = f"""<main id="main" class="wrap" style="padding-top:44px">
<div class="crumb"><a href="{SITE}">Each Dot</a> / Films</div>
<h1 style="font-size:clamp(34px,4.4vw,48px);font-weight:800;margin:14px 0 10px">All films</h1>
<p class="lead" style="margin:0 0 28px;max-width:720px">{len(built)} films so far, each answering one question. Pick a genre, or search.</p>
<ul class="topic-links row">{"".join(f'<li><a href="{SITE}topics/{t["slug"]}/">{esc(t["name"])}</a><span>{len(t["films"])} films</span></li>' for t in TOPICS)}</ul>
<div class="find"><input type="search" placeholder="Search {len(built)} films: flag, empires, Dhaka…" aria-label="Search films" data-find><span class="mono" data-find-count></span></div>
<div class="filters mono" role="group" aria-label="Filter films by genre">{chips}</div>
<div class="cards" data-grid>{soon_films}{''.join(card(x) for x in newest)}</div></main>
"""
    films_ld = {"@context": "https://schema.org", "@graph": [org(), website(),
        {"@type": "CollectionPage", "@id": SITE + "films/", "url": SITE + "films/", "name": "All Each Dot films", "isPartOf": {"@id": SITE + "#site"},
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": b["url"], "name": b["question"]} for i, b in enumerate(newest)]}}]}
    (WEB / "films").mkdir(exist_ok=True)
    (WEB / "films/index.html").write_text(head("All films: history, cities and world data | Each Dot", f"All {len(built)} Each Dot explainer films on history, cities, architecture, geography and population, with short answers, transcripts and sources.",
                                               SITE + "films/", films_ld) + nav("films") + films_main + footer(), encoding="utf-8")

    # ----- facts -----
    n_facts = sum(len(b["facts"]) for b in built)
    fchips = '<button class="on" data-filter="all">All</button>' + "".join(
        f'<button data-filter="{slugify(cat)}">{cat}</button>' for cat, _ in CATEGORIES if any(b["category"] == cat for b in built))
    fitems = "".join(f"""<li class="fact" data-topics="{slugify(b['category'])} {slugify(b['sub'])}"><b>{esc(x['value'])}</b><span>{esc(x['label'])}</span>
<a href="{b['url']}"><span class="mono">{esc(b['sub'])}</span>{esc(b['short_title'])} →</a></li>""" for b in newest for x in b["facts"])
    facts_main = f"""<main id="main" class="wrap" style="padding-top:44px">
<div class="crumb"><a href="{SITE}">Each Dot</a> / Facts</div>
<h1 style="font-size:clamp(34px,4.4vw,48px);font-weight:800;margin:14px 0 10px">{n_facts} facts from our films</h1>
<p class="lead" style="margin:0 0 28px;max-width:720px">Every number here comes from a film and is checked against a named source on that film's page. Tap a fact to see the film behind it.</p>
<div class="find"><input type="search" placeholder="Search facts: elephant, 1971, muslin…" aria-label="Search facts" data-find><span class="mono" data-find-count></span></div>
<div class="filters mono" role="group" aria-label="Filter facts by category">{fchips}</div>
<ul class="facts-grid" data-grid>{fitems}</ul></main>
"""
    facts_ld = {"@context": "https://schema.org", "@graph": [org(), website(),
        {"@type": "CollectionPage", "@id": SITE + "facts/", "url": SITE + "facts/", "name": "Facts from Each Dot films", "isPartOf": {"@id": SITE + "#site"}}]}
    (WEB / "facts").mkdir(exist_ok=True)
    (WEB / "facts/index.html").write_text(head(f"{n_facts} sourced facts from our films | Each Dot", cut(f"{n_facts} short, sourced facts from Each Dot films on history, cities, nature, people and design. Each links to the film and its sources.", 160),
                                               SITE + "facts/", facts_ld) + nav("facts") + facts_main + footer(), encoding="utf-8")

    # ----- about / method / 404 -----
    prose_pages(built, state)
    topic_pages(built, state)

    # ----- machine files -----
    carousel_images = "".join(f"<image:image><image:loc>{SITE}downloads/{x['cover']}</image:loc></image:image>" for x in json.loads((WEB / "tools/downloads.json").read_text(encoding="utf-8")))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
          f"<url><loc>{SITE}</loc><lastmod>{max(b['modified'] for b in built)}</lastmod></url>",
          f"<url><loc>{SITE}films/</loc><lastmod>{max(b['modified'] for b in built)}</lastmod></url>",
          f"<url><loc>{SITE}facts/</loc><lastmod>{max(b['modified'] for b in built)}</lastmod></url>"]
    sm.append(f"<url><loc>{SITE}carousels/</loc><lastmod>{changed('page:carousels/', (WEB / 'tools/downloads.json').read_text())}</lastmod>{carousel_images}</url>")
    for p in ["about/", "method/", "press/"] + [f"topics/{t['slug']}/" for t in TOPICS]:
        sm.append(f"<url><loc>{SITE}{p}</loc><lastmod>{state['page:' + p]['modified']}</lastmod></url>")
    for b in built:
        sm.append(f"""<url><loc>{b['url']}</loc><lastmod>{b['modified']}</lastmod><video:video>
<video:thumbnail_loc>{b['thumb']}</video:thumbnail_loc><video:title>{esc(b['title'])}</video:title>
<video:description>{esc(b['answer'])}</video:description><video:player_loc>https://www.youtube-nocookie.com/embed/{b['id']}</video:player_loc>
<video:duration>{b['secs']}</video:duration><video:publication_date>{b['date']}</video:publication_date></video:video></url>""")
    sm += [f"<url><loc>{SITE}{k}</loc><lastmod>{v['modified']}</lastmod></url>" for k, v in sorted(bn_state.items())]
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

    (WEB / "robots.txt").write_text(f"# Search engines and AI assistants are welcome to read every page.\n# A guide to the site for AI assistants: {SITE}llms.txt\n\nUser-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")

    llms = ["# Each Dot", "", f"> {INTRO} Short explainer films and data races about history, cities, architecture, geography and population, told in maps, numbers and drawings. Every number is checked against a named source. Each film page has a short answer, key facts, chapters, the full transcript and the sources.", "",
            NOT_US, "", f"Website: {SITE}", f"YouTube: {CHANNEL}", "Contact: eachdotmedia@gmail.com", "",
            f"Full text of every film page in one file: {SITE}llms-full.txt", ""]
    for key, (name, _) in SERIES.items():
        llms.append(f"## {name}")
        llms += [f"- [{b['question']}]({b['url']}index.md): {cut(b['answer'], 220)}" for b in newest if b.get("series") == key]
        llms.append("")
    llms += ["## Facts and data", f"- [All the key facts]({SITE}facts/): every checked number from the films on one page, each with its source film", f"- [All films]({SITE}films/): the full list, by series and genre"]
    llms += [f"- [{b['table']['dataset']} (CSV)]({SITE}data/{b['table']['csv']}): data file behind the film \"{b['short_title']}\"" for b in newest if (b.get("table") or {}).get("csv")] + [""]
    llms += ["## Free PDFs", f"- [All free PDF carousels]({SITE}carousels/): ten-page illustrated summaries of the Bangladesh films"] + [""]
    llms += ["## Topics"] + [f"- [{t['name']}]({SITE}topics/{t['slug']}/): {t['desc']}" for t in TOPICS] + [""]
    for k, (name, films_in) in {"bn": ("Bangla (বাংলা)", "Bangla"), "hi": ("Hindi (हिन्दी)", "Hindi"), "ur": ("Urdu (اردو)", "Urdu")}.items():
        said = {} if k == "bn" else json.loads((WEB / f"tools/langs/{k}.json").read_text(encoding="utf-8"))
        def native(b):  # the question as that page asks it, so a search in that language finds the right page
            if k != "bn": return next((v for q, v in said.items() if norm_en(q) == norm_en(b["question"])), b["question"])
            return html.unescape(re.search(r"<title>(.*?)(?: \| Each Dot)?</title>", (WEB / "bn/films" / b["slug"] / "index.html").read_text(encoding="utf-8"), re.S)[1])
        llms += [f"## {name}", f"- [The whole site to read in {films_in}]({SITE}{k}/): short answers, key facts, questions and sources (the films are in English with {films_in} subtitles)"]
        llms += [f"- [{native(b)}]({SITE}{k}/films/{b['slug']}/): {b['question']}" for b in newest if b["slug"] in HAS_FILM[k]] + [""]
    llms += ["## About", f"- [Press and teachers]({SITE}press/): how to credit, embed and reuse our films and data", f"- [About Each Dot]({SITE}about/): who we are, what we are not, corrections policy and contact",
             f"- [How we research]({SITE}method/): how a film goes from question to sourced answer", "",
             "## Official profiles"] + [f"- {n}: {u}" for n, u in PROFILES] + [""]
    (WEB / "llms.txt").write_text("\n".join(llms), encoding="utf-8")
    full = ["# Each Dot: full text of every film page", "", INTRO, "", NOT_US, "", f"Website: {SITE}", ""]
    for b in newest:
        full += ["---", "", b["md"]]
    (WEB / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    build_packs()
    key = "e4c3d1a9b7f24c58a6d0e2f1b3c5d7e9"
    (WEB / f"{key}.txt").write_text(key, encoding="utf-8")
    state_p.write_text(json.dumps(state, indent=1, sort_keys=True))
    print(f"done: {len(built)} film pages for {SITE}")


def topic_pages(built, st):
    """Hub pages: one per topic in tools/topics.json, with a sourced table and every film's answers."""
    by = {b["slug"]: b for b in built}
    def save(slug, title, desc, body, node):
        key = "page:" + slug
        h = hashlib.sha256(body.encode()).hexdigest()[:16]
        if st.get(key, {}).get("h") != h:
            st[key] = {"h": h, "modified": TODAY}
        page = {"@id": SITE + slug, "url": SITE + slug, "name": title.split(" | ")[0], "description": desc, "inLanguage": "en", "dateModified": st[key]["modified"],
                "isPartOf": {"@id": SITE + "#site"}, "publisher": {"@id": SITE + "#org"}, **node}
        crumbs = [("Each Dot", SITE)] + ([("Films", SITE + "films/")] if slug.startswith("topics/") else []) + [(title.split(":")[0].split(" | ")[0], SITE + slug)]
        ld = {"@context": "https://schema.org", "@graph": [org(), website(), page, {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]}]}
        (WEB / slug).mkdir(parents=True, exist_ok=True)
        (WEB / slug / "index.html").write_text(head(title, desc, SITE + slug, ld) + nav("films" if slug.startswith("topics/") else "") + body + footer(), encoding="utf-8")
    for t in TOPICS:
        fl = [by[s] for s in t["films"] if s in by]
        rows = ""
        for r in t["rows"]:
            f = by.get(r[-1])
            if not f:
                continue
            rows += f'<tr><th scope="row">{esc(r[0])}</th>' + "".join(f'<td data-l="{esc(h)}">{esc(c)}</td>' for h, c in zip(t["head"][1:], r[1:-1])) + f'<td><a href="{f["url"]}">{esc(f["short_title"])}</a></td></tr>'
        films = "".join(f"""<section class="tfilm"><a class="tthumb" href="{f['url']}" tabindex="-1" aria-hidden="true"><img src="{f['thumb_hq']}" alt="" width="480" height="270" loading="lazy"></a><div>
<h3><a href="{f['url']}">{esc(f['question'])}</a></h3><p>{esc(cut(f['answer'], 230))}</p>
<ul>{''.join(f'<li><a href="{f["url"]}#{slugify(q["q"])}">{esc(q["q"])}</a></li>' for q in f.get('qa', [])[:3])}</ul></div></section>""" for f in fl)
        others = "".join(f'<li><a href="{SITE}topics/{o["slug"]}/">{esc(o["name"])}</a><span>{len(o["films"])} films</span></li>' for o in TOPICS if o is not t)
        body = f"""<main id="main" class="narrow fp topic">
<div class="crumb"><a href="{SITE}">Each Dot</a> / <a href="{SITE}films/">Films</a> / {esc(t['name'])}</div>
<h1>{esc(t['h1'])}</h1>
<div class="answer"><span class="kicker">Short answer</span><p>{esc(t['answer'])}</p></div>
<h2>{esc(t['table_title'])}</h2><div class="tbl wrap-text" tabindex="0" role="region" aria-label="{esc(t['table_title'])}"><table><thead><tr>{''.join(f'<th scope="col">{esc(h)}</th>' for h in t['head'])}</tr></thead><tbody>{rows}</tbody></table></div>
<p class="tbl-note">{esc(t['note'])}</p>
<h2>The films</h2>{films}
<h2>Other topics</h2><ul class="topic-links">{others}</ul></main>
"""
        save(f"topics/{t['slug']}/", t["title"], t["desc"], body, {"@type": "CollectionPage", "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f["url"], "name": f["question"]} for i, f in enumerate(fl)]}})
    csvs = "".join(f'<li><a href="{SITE}data/{b["table"]["csv"]}" download>{esc(b["table"]["dataset"])} (CSV)</a>, from <a href="{b["url"]}">{esc(b["short_title"])}</a></li>' for b in built if (b.get("table") or {}).get("csv"))
    press = f"""<main id="main" class="narrow prose">
<div class="crumb"><a href="{SITE}">Each Dot</a> / Press and teachers</div>
<h1>For press and teachers</h1>
<p class="lead">Use our films in an article or a lesson. You do not need to ask first. Please credit Each Dot and link to the film's page.</p>
<h2>About Each Dot, in one paragraph</h2>
<p>{INTRO} It is an independent explainer channel founded in November 2026. Each short film answers one question about history, cities, architecture, geography or population with maps, numbers and drawings, and lists its sources. There are {len(built)} films so far.</p>
<h2>Show a film</h2>
<p>Every film page has a box called "Put this film on your site" with a code to copy. For a class, the page also has the full transcript, the key facts and the sources, and YouTube has subtitles in {SUB_LANGS} languages.</p>
<h2>Quote a fact</h2>
<p>Every <a href="{SITE}facts/">fact on this site</a> links to its film, and each film page lists where the numbers come from. The "How to cite this film" box gives a ready line to copy. Please check the original source too when a number matters to your story.</p>
<h2>Free data files</h2><ul>{csvs}</ul>
<h2>Free PDFs for class</h2><p>Our <a href="{SITE}carousels/">carousels</a> are short illustrated PDFs you can print or put on a screen.</p>
<h2>Logo</h2><p><a href="{SITE}assets/mark.svg" download>Mark (SVG)</a> · <a href="{SITE}assets/icon-512.png" download>Icon (PNG)</a>. The name is written "Each Dot", as two words.</p>
<h2>Contact</h2><p>Email <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a> for questions or corrections.</p>
</main>
"""
    save("press/", "For press and teachers | Each Dot", "Use Each Dot films in an article or a lesson: embed codes, how to credit, free data files, printable PDFs, our logo and how to contact us.", press, {"@type": "WebPage", "about": {"@id": SITE + "#org"}})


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
        (WEB / slug / "index.html").write_text(head(title, cut(desc, 160, .7), SITE + slug, ld) + nav(slug.strip("/")) + body + footer(), encoding="utf-8")
    nf = f"""<main id="main" class="narrow prose"><h1>This dot isn't connected.</h1>
<p class="lead">The page you asked for isn't here. It may have moved.</p>
<div class="actions"><a class="btn y" href="{SITE}films/">See all films</a><a class="btn" href="{SITE}">Go home</a></div></main>
"""
    (WEB / "404.html").write_text(head("Page not found | Each Dot", "This page isn't here.", SITE + "404.html", {"@context": "https://schema.org", "@type": "WebPage", "name": "Not found"})
                                  .replace('<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">', '<meta name="robots" content="noindex">')
                                  + nav() + nf + footer(), encoding="utf-8")


def build_packs():
    """Source packs: unlisted pages (noindex, not in the sitemap) linked from the welcome email."""
    packs = json.loads((WEB / "tools/packs.json").read_text(encoding="utf-8"))
    for slug, pk in packs.items():
        film = SITE + "films/" + pk["film"] + "/"
        li = lambda xs: "".join(f"<li>{x}</li>" for x in xs)
        srcs = "".join(f'<li><a href="{esc(x["url"])}">{esc(x["name"])}</a>{(" " + esc(x["note"])) if x.get("note") else ""}</li>' for x in pk["sources"])
        cutf = "".join(f'<li><b>{esc(x["head"])}</b> {esc(x["text"])} <span class="src-note">Source: {esc(x["src"])}</span></li>' for x in pk["cut"])
        body = f"""<main id="main" class="narrow prose pack">
<span class="kicker">Each Dot source pack</span>
<h1>{esc(pk["title"])}</h1>
<p class="lead">{esc(pk["intro"])}</p>
<div class="actions"><a class="btn y" href="{film}">Watch the film</a><a class="btn" href="{SITE}downloads/{pk["pdf"]}" download>Download the carousel (PDF, {pk["pdf_pages"]} pages)</a></div>
<h2>Facts we cut from the film</h2><ol class="cut">{cutf}</ol>
<h2>What we could not confirm</h2><p>{esc(pk["cnc_intro"])}</p><ul>{li(esc(x) for x in pk["could_not_confirm"])}</ul>
<h2>Every source we used</h2><ol class="src">{srcs}</ol>
<h2>How we checked</h2><p>{esc(pk["method"])} <a href="{SITE}method/">How we research</a></p>
<p class="fine">Spotted a mistake? Write to <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a> and we will correct it, with the date.</p>
</main>
"""
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": pk["title"], "url": SITE + f"pack/{slug}/"}
        page = head(pk["title"] + " | Each Dot", cut(pk["intro"], 160), SITE + f"pack/{slug}/", ld).replace(
            '<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">', '<meta name="robots" content="noindex">')
        (WEB / "pack" / slug).mkdir(parents=True, exist_ok=True)
        (WEB / "pack" / slug / "index.html").write_text(page + nav() + body + footer(), encoding="utf-8")
    # Carousel downloads: public gallery with the sign-up, unlisted library after confirming.
    dl = json.loads((WEB / "tools/downloads.json").read_text(encoding="utf-8"))
    def tile(x, get):
        btn = (f'<a class="btn y sm" href="{SITE}downloads/{x["pdf"]}" download>Download PDF · {x["mb"]} MB</a>' if get
               else f'<a class="btn sm" href="{SITE}films/{x["film"]}/">Watch the film</a>')
        return (f'<li class="dl-card"><img src="{SITE}downloads/{x["cover"]}" alt="Cover of the carousel: {esc(x["title"])}" width="480" height="600" loading="lazy">'
                f'<h3>{esc(x["title"])}</h3><p class="dl-meta">{x["pages"]} slides · PDF</p>{btn}</li>')
    # One card per carousel: swipe preview, own download button, one-field sheet, file starts at once (assets/downloads.js).
    comm = [(n, u) for n, u in COMMUNITY if u]
    def card(x):
        slides = "".join(f'<img src="{SITE}downloads/preview/{f}" alt="Slide {i} of {x["pages"]}: {esc(x["title"])}" width="640" height="800" loading="lazy">' for i, f in enumerate(x["previews"], 1))
        return (f'<li class="dl-card" id="{x["key"]}"><div class="dl-swipe" tabindex="0" aria-label="Preview slides">{slides}'
                f'<span class="dl-more">+{x["pages"] - len(x["previews"])} more in the PDF</span></div>'
                f'<h3>{esc(x["title"])}</h3><p class="dl-meta">{x["pages"]} slides · PDF · {x["mb"]} MB</p>'
                f'<a class="btn y dl-get" href="{SITE}downloads/{x["pdf"]}" data-pdf="{SITE}downloads/{x["pdf"]}" data-title="{esc(x["title"])}" data-cover="{SITE}downloads/{x["cover"]}">Download free PDF</a>'
                f'<a class="dl-film" href="{SITE}films/{x["film"]}/">Watch the film</a></li>')
    joins = "".join(f'<a class="btn sm" href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in comm)
    gal = f"""<main id="main" class="wrap dl">
<span class="kicker">Free downloads</span>
<h1>Our carousels, free as <span class="chip">PDFs</span>.</h1>
<p class="lead">Swipe a preview, tap download, and the PDF is yours in seconds. Use them in class, share them, print them.</p>
<ul class="dl-grid">{"".join(card(x) for x in dl)}</ul>
<p class="fine">Free for personal and classroom use. Please credit Each Dot and link to eachdot.org when you share a slide.</p>
</main>
<dialog class="dl-sheet" id="dl-sheet" aria-labelledby="dl-h">
<form class="dl-form" data-clarity-mask="true" id="dl-form" action="{NEWSLETTER_ACTION}" method="post" novalidate>
<button class="dl-x" type="button" id="dl-x" aria-label="Close">×</button>
<div class="dl-step1"><img id="dl-cover" src="" alt="" width="96" height="120">
<div><p class="kicker">Free PDF</p><h2 id="dl-h">Where should we send new ones?</h2>
<p class="dl-sub">Your download starts the moment you tap the button.</p></div>
<label class="vh" for="dl-email">Email address</label>
<input id="dl-email" name="email_address" type="email" inputmode="email" autocomplete="email" placeholder="you@example.com" required>
<button class="btn y" type="submit" id="dl-go">Download now</button>
<p class="dl-trust">Free. One email when a new film comes out. Unsubscribe any time. <a href="{SITE}privacy.html#email">Privacy</a></p>
<button class="dl-skip" type="button" id="dl-skip">Already on our list? Download without email</button></div>
<div class="dl-step2" hidden><p class="dl-ok">✓ Downloading <b id="dl-name"></b></p>
<p class="dl-sub">Thanks for joining. Next time it is one tap, no email needed.</p>
<div id="dl-list"></div>
{('<p class="dl-join">Get new films first:</p><div class="dl-joins">' + joins + '</div>') if joins else ''}</div>
</form></dialog>
"""
    gp = head("Free carousels to download | Each Dot", f"Download all {len(dl)} Each Dot carousels as free PDFs: the parliament, the taka, the flag, muslin, the Sundarbans and more.", SITE + "carousels/",
              {"@context": "https://schema.org", "@graph": [org(), website(), {"@type": "CollectionPage", "@id": SITE + "carousels/", "name": "Free Each Dot carousels", "url": SITE + "carousels/",
               "isPartOf": {"@id": SITE + "#site"}, "mainEntity": {"@type": "ItemList", "itemListElement": [
                   {"@type": "ListItem", "position": i, "item": {"@type": "DigitalDocument", "@id": SITE + "carousels/#" + x["key"], "name": x["title"], "url": SITE + "carousels/#" + x["key"],
                    "encodingFormat": "application/pdf", "image": SITE + "downloads/" + x["cover"], "isAccessibleForFree": True, "inLanguage": "en",
                    "publisher": {"@id": SITE + "#org"}, "isBasedOn": SITE + "films/" + x["film"] + "/"}} for i, x in enumerate(dl, 1)]}}]})
    (WEB / "carousels").mkdir(exist_ok=True)
    (WEB / "carousels" / "index.html").write_text(gp + nav("carousels") + gal + footer(f'<script src="{SITE}assets/downloads.js?v={ver("downloads.js")}" defer></script>').replace(signup(), ""), encoding="utf-8")
    lib = f"""<main id="main" class="wrap dl">
<span class="kicker">Your downloads</span>
<h1>Thanks for <span class="chip">joining</span>.</h1>
<p class="lead">Here is every Each Dot carousel as a PDF. Keep this page: we add each new carousel here, and we will email you when we do.</p>
<p><a class="btn" href="{SITE}pack/taka/">Open the taka source pack</a></p>
<ul class="dl-grid">{"".join(tile(x, True) for x in dl)}</ul>
<p class="fine">Free for personal and classroom use. Please credit Each Dot and link to eachdot.org when you share a slide.</p>
</main>
"""
    lp = head("Your downloads | Each Dot", "Every Each Dot carousel as a PDF.", SITE + "library/",
              {"@context": "https://schema.org", "@type": "WebPage", "name": "Your downloads", "url": SITE + "library/"}).replace(
        '<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">', '<meta name="robots" content="noindex">')
    (WEB / "library").mkdir(exist_ok=True)
    (WEB / "library" / "index.html").write_text(lp + nav() + lib + footer().replace(signup(), ""), encoding="utf-8")
    # Thank-you page Kit redirects to after a sign-up (instead of Kit's own page).
    thanks = f"""<main id="main" class="narrow thanks">
<div class="thanks-card"><span class="thanks-dot" aria-hidden="true"></span>
<span class="kicker">Almost there</span>
<h1>Check your <span class="chip">inbox</span>.</h1>
<p class="lead">We just sent you one email from Each Dot. Click the button inside to confirm, and your downloads open straight away.</p>
<p class="fine">Nothing there after a few minutes? Look in Spam or Promotions, or write to <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a>.</p>
<div class="actions"><a class="btn y" href="{SITE}films/">Watch a film while you wait</a><a class="btn" href="{SITE}">Back to Each Dot</a></div>
</div></main>
"""
    tp = head("Check your inbox | Each Dot", "Confirm your email to get the Each Dot source pack.", SITE + "pack/thanks/",
              {"@context": "https://schema.org", "@type": "WebPage", "name": "Check your inbox", "url": SITE + "pack/thanks/"}).replace(
        '<meta name="robots" content="max-snippet:-1, max-image-preview:large, max-video-preview:-1">', '<meta name="robots" content="noindex">')
    (WEB / "pack" / "thanks").mkdir(parents=True, exist_ok=True)
    (WEB / "pack" / "thanks" / "index.html").write_text(tp + nav() + thanks + footer().replace(signup(), ""), encoding="utf-8")
    # ----- the rest of the site in Bangla: last, because it reads the finished English pages -----
    if subprocess.run([sys.executable, "-I", str(WEB / "tools/bangla/site_bn.py")], env={**os.environ, "EACHDOT_SITE": SITE}).returncode:
        print("BANGLA SITE FAILED: the English pages are fine, the Bangla ones are from the last good build")
    for k in (x for x in LANGS if x != "bn"):
        if subprocess.run([sys.executable, "-I", str(WEB / "tools/langs/site_lang.py"), k], env={**os.environ, "EACHDOT_SITE": SITE}).returncode:
            print(f"{k.upper()} SITE FAILED: the other languages are fine, this one is from the last good build")


if __name__ == "__main__":
    main()
