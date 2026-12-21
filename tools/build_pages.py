#!/usr/bin/env python3
"""Build the Each Dot film pages, home page, sitemap and llms.txt.

Run from anywhere:  python3 -I "Each Dot Brand/website/tools/build_pages.py"
A film gets a page only once YouTube shows it as public, so scheduled films
appear on the first run after their release. Safe to run daily.
"""
import html, json, re, sys, urllib.request, datetime
from pathlib import Path

SITE = "https://fekan2dev.github.io/eachdot/"
WEB = Path(__file__).resolve().parents[1]
DOCS = WEB.parents[1]  # .../Documentry
CHANNEL = "https://www.youtube.com/@eachdot"
SAME_AS = [CHANNEL, "https://www.youtube.com/channel/UCF82afU5wkcN83Y4m1rduUw", "https://www.instagram.com/each_dot", "https://www.facebook.com/eachdot",
           "https://www.tiktok.com/@eachdot", "https://www.linkedin.com/company/eachdot"]
ORG = {"@type": "Organization", "@id": SITE + "#org", "name": "Each Dot", "url": SITE,
       "logo": SITE + "assets/icon-512.png", "email": "eachdotmedia@gmail.com",
       "slogan": "Each dot, connected.", "alternateName": ["EachDot", "Each Dot explainers"],
       "foundingDate": "2026-11",
       "description": "Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day. Short explainer films and data races about history, cities, architecture, geography and population, told in maps, numbers and drawings, with every number sourced.",
       "knowsAbout": ["History", "Geography", "Architecture", "Cities", "Population", "Data visualization", "Bar chart race",
                      "Jatiya Sangsad Bhaban", "Louis Kahn", "Sundarbans", "Dhaka muslin", "Somapura Mahavihara",
                      "Bangladeshi taka", "Flag of Bangladesh", "Cycle rickshaw", "Air pollution", "Religion", "Languages", "Empires"],
       "sameAs": SAME_AS}
esc = html.escape


def fetch(vid):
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
    v = d["videoDetails"]
    mf = d["microformat"]["playerMicroformatRenderer"]
    if v.get("isPrivate") or mf.get("isUnlisted"):
        return None
    return {"title": v["title"], "desc": v["shortDescription"], "secs": int(v["lengthSeconds"]),
            "date": mf.get("publishDate") or mf.get("uploadDate")}


def ts(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def split_desc(desc):
    chapters, intro = [], []
    lines = desc.split("\n")
    for ln in lines:
        m = re.match(r"^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$", ln.strip())
        if m:
            chapters.append((ts(m.group(1)), m.group(1), m.group(2)))
    for para in desc.split("\n\n"):
        p = para.strip()
        if not p or p.startswith(("Credits", "—", "#", "Chapters", "Sources")) or re.match(r"^\d{1,2}:\d{2}", p):
            break
        if p.startswith("This is Sheet"):
            continue
        intro.append(p)
    credits = ""
    m = re.search(r"\n(Credits|Sources)\n(.+?)(\n\n|$)", desc, re.S)
    if m:
        credits = m.group(2).strip()
    return intro, chapters, credits


def read_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8").strip()):
        ln = block.strip().split("\n")
        if len(ln) < 3 or "-->" not in ln[1]:
            continue
        h, m, s = ln[1].split("-->")[0].strip().replace(",", ".").split(":")
        cues.append((int(h) * 3600 + int(m) * 60 + float(s), " ".join(x.strip() for x in ln[2:])))
    return cues


def transcript_html(cues, chapters):
    bounds = [c[0] for c in chapters] or [0]
    out, cur, idx = [], [], 0
    def flush():
        if cur:
            out.append("<p>" + esc(" ".join(cur)) + "</p>")
            cur.clear()
    for t, text in cues:
        while idx + 1 < len(bounds) and t >= bounds[idx + 1]:
            flush()
            idx += 1
            out.append(f'<h3 id="t{bounds[idx]}">{esc(chapters[idx][2])}</h3>')
        cur.append(text)
    flush()
    head = f'<h3 id="t0">{esc(chapters[0][2])}</h3>' if chapters else ""
    return head + "\n".join(out)


def iso_dur(s):
    return f"PT{s // 60}M{s % 60}S"


def page(title, desc, canonical, body, jsonld, image=None):
    img = image or SITE + "assets/icon-512.png"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="{SITE}assets/mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="{SITE}assets/site.css">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Each Dot">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>
<body>
<div class="wrap">
<header><img src="{SITE}assets/mark.svg" alt="Each Dot mark" width="48" height="48"><a href="{SITE}">Each Dot<span>.</span></a></header>
{body}
<footer><a href="{SITE}">All films</a> · <a href="{CHANNEL}">YouTube</a> · <a href="{SITE}privacy.html">Privacy policy</a> · <a href="{SITE}terms.html">Terms of service</a><br>© {datetime.date.today().year} Each Dot · Each dot, connected.</footer>
</div>
</body>
</html>
"""


def main():
    films = json.loads((WEB / "tools/films.json").read_text())
    built = []
    for f in films:
        info = fetch(f["id"])
        if not info:
            print("skip (not public yet):", f["slug"])
            continue
        intro, chapters, credits = split_desc(info["desc"])
        cues = read_srt(DOCS / f["srt"])
        url = f"{SITE}films/{f['slug']}/"
        thumb = f"https://i.ytimg.com/vi/{f['id']}/maxresdefault.jpg"
        summary = re.sub(r"\s+", " ", intro[0] if intro else info["title"]).strip()
        clips = []
        for i, (sec, label, name) in enumerate(chapters):
            end = chapters[i + 1][0] if i + 1 < len(chapters) else info["secs"]
            clips.append({"@type": "Clip", "name": name, "startOffset": sec, "endOffset": end,
                          "url": f"https://www.youtube.com/watch?v={f['id']}&t={sec}s"})
        video = {"@type": "VideoObject", "@id": url + "#video", "name": info["title"],
                 "description": " ".join(intro) or info["title"], "thumbnailUrl": [thumb],
                 "uploadDate": info["date"], "duration": iso_dur(info["secs"]),
                 "embedUrl": f"https://www.youtube.com/embed/{f['id']}",
                 "url": f"https://www.youtube.com/watch?v={f['id']}", "inLanguage": "en",
                 "publisher": {"@id": SITE + "#org"}, "creator": {"@id": SITE + "#org"},
                 "transcript": " ".join(t for _, t in cues)}
        if clips:
            video["hasPart"] = clips
        ld = {"@context": "https://schema.org", "@graph": [
            ORG, video,
            {"@type": "WebPage", "@id": url, "url": url, "name": info["title"], "primaryImageOfPage": thumb,
             "mainEntity": {"@id": url + "#video"}, "isPartOf": {"@id": SITE + "#site"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Each Dot", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": f["topic"], "item": SITE + "#" + re.sub(r'\W+', '-', f['topic'].lower())},
                {"@type": "ListItem", "position": 3, "name": info["title"], "item": url}]}]}
        chap_html = "".join(
            f'<li><a href="https://www.youtube.com/watch?v={f["id"]}&amp;t={s}s">{esc(l)}</a> · <a href="#t{s}">{esc(n)}</a></li>'
            for s, l, n in chapters)
        body = f"""<p class="muted">{esc(f['topic'])} · {info['date'][:10]} · {info['secs'] // 60}:{info['secs'] % 60:02d}</p>
<h1>{esc(info['title'])}</h1>
<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{f['id']}" title="{esc(info['title'])}" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
<p><a href="https://www.youtube.com/watch?v={f['id']}">Watch on YouTube</a></p>
{''.join('<p class="lead">' + esc(p) + '</p>' for p in intro)}
{'<h2>Chapters</h2><ol class="chapters">' + chap_html + '</ol>' if chapters else ''}
<h2>Full transcript</h2>
<div class="transcript">{transcript_html(cues, chapters)}</div>
{'<h2>Sources and credits</h2><p class="muted">' + esc(credits).replace(chr(10), '<br>') + '</p>' if credits else ''}
"""
        out = WEB / "films" / f["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(info["title"] + " | Each Dot", summary[:300], url, body, ld, thumb), encoding="utf-8")
        built.append({**f, **info, "url": url, "summary": summary, "thumb": thumb})
        print("built:", f["slug"])

    # home page
    groups = {}
    for b in built:
        groups.setdefault(b["topic"], []).append(b)
    lists = ""
    for topic, items in groups.items():
        items.sort(key=lambda b: b["date"], reverse=True)
        lists += f'<h2 id="{re.sub(r"\W+", "-", topic.lower())}">{esc(topic)}</h2><ul class="films">' + "".join(
            f'<li><a href="{b["url"]}">{esc(b["title"])}</a><br><span class="muted">{esc(b["summary"][:180])}</span></li>' for b in items) + "</ul>"
    home_ld = {"@context": "https://schema.org", "@graph": [
        ORG, {"@type": "WebSite", "@id": SITE + "#site", "url": SITE, "name": "Each Dot", "publisher": {"@id": SITE + "#org"}},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": b["url"], "name": b["title"]} for i, b in enumerate(built)]}]}
    links = "".join(f'<li><a href="{u}">{n}</a></li>' for n, u in zip(
        ["YouTube", "Instagram", "Facebook", "TikTok", "LinkedIn"], [CHANNEL] + SAME_AS[2:]))
    home = f"""<h1>Each dot, <span class="chip">connected</span>.</h1>
<p class="lead">Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day.</p>
<p class="lead">Every film starts with one question and answers it in maps, numbers and drawings: why a parliament has no dome, why the circle on a flag is not in the centre, which religion will be the biggest by 2075. Every number is sourced, and each page below has the film, its chapters, the full transcript and the sources.</p>
<p>New films come out on YouTube, with vertical versions on Instagram, Facebook, TikTok and LinkedIn. Each film below has its full transcript, chapters and sources.</p>
<ul class="links">{links}</ul>
{lists}
<h2>Contact</h2>
<p>Email <a href="mailto:eachdotmedia@gmail.com">eachdotmedia@gmail.com</a></p>"""
    (WEB / "index.html").write_text(page("Each Dot: short films that explain the world with data",
        "Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day. Short explainer films in maps, numbers and drawings, with full transcripts and sources.",
        SITE, home, home_ld), encoding="utf-8")

    # sitemap with video entries
    today = datetime.date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">',
          f"<url><loc>{SITE}</loc><lastmod>{today}</lastmod></url>"]
    for b in built:
        sm.append(f"""<url><loc>{b['url']}</loc><lastmod>{b['date'][:10]}</lastmod><video:video>
<video:thumbnail_loc>{b['thumb']}</video:thumbnail_loc><video:title>{esc(b['title'])}</video:title>
<video:description>{esc(b['summary'][:2000])}</video:description><video:player_loc>https://www.youtube.com/embed/{b['id']}</video:player_loc>
<video:duration>{b['secs']}</video:duration><video:publication_date>{b['date']}</video:publication_date></video:video></url>""")
    sm.append("</urlset>")
    (WEB / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")

    # llms.txt
    llms = ["# Each Dot", "",
            "> Each Dot reveals the stories, design decisions and hidden connections behind the world we see every day. Short explainer films and data races about history, cities, architecture, geography and population, told in maps, numbers and drawings. Every number is checked against a named source. Each page below has the film, its chapters, the full transcript and the sources.", "",
            "Each Dot is an independent explainer channel founded in November 2026. It is not affiliated with OpenAI's ChatGPT Dots, with apps or products named Dots or EachDot, or with the eachdot.com website.",
            "", f"YouTube: {CHANNEL}", "Contact: eachdotmedia@gmail.com", ""]
    for topic, items in groups.items():
        llms.append(f"## {topic}")
        llms += [f"- [{b['title']}]({b['url']}): {b['summary'][:200]}" for b in items]
        llms.append("")
    llms += ["## About", "- [Each Dot home](" + SITE + "): what we make and how we source it. Contact: eachdotmedia@gmail.com", "",
             "## Official profiles"] + [f"- {n}: {u}" for n, u in [("YouTube", CHANNEL), ("Instagram", SAME_AS[2]), ("Facebook", SAME_AS[3]), ("TikTok", SAME_AS[4]), ("LinkedIn", SAME_AS[5])]] + [""]
    (WEB / "llms.txt").write_text("\n".join(llms), encoding="utf-8")
    print(f"done: {len(built)} film pages")


if __name__ == "__main__":
    main()
