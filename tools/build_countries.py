"""Which countries each Each Dot film mentions (in its voice-over) or covers (in its data).
Writes tools/countries.json for the home-page globe. Run from anywhere:  python3 -I tools/build_countries.py
"""
import json, re, sys, collections, os
# workspace root = three folders above this file (website/tools -> Documentry)
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")) + "/"
ne = json.load(open(R + "Dhaka Rickshaw Explainer/assets/map/ne_50m_countries.geojson"))
C = {}
for f in ne["features"]:
    p = f["properties"]; iso = p.get("ADM0_A3") or p.get("ISO_A3")
    names = {p.get(k) for k in ("NAME", "NAME_LONG", "ADMIN", "NAME_EN", "NAME_SORT") if p.get(k)}
    a2 = p.get("ISO_A2_EH") if p.get("ISO_A2") in (None, "-99") else p.get("ISO_A2")
    C[iso] = {"name": p.get("NAME_EN") or p.get("NAME"), "names": names, "lat": p.get("LABEL_Y"), "lon": p.get("LABEL_X"), "a2": (a2 or "").lower(), "pop": p.get("POP_EST") or 0}
alias = {"USA": ["United States", "US", "U.S.", "America", "USA"], "GBR": ["Britain", "UK", "U.K.", "England", "Great Britain", "British"], "CHN": ["China", "Chinese"], "IND": ["India", "Indian"], "PAK": ["Pakistan"], "COD": ["DR Congo", "Congo-Kinshasa", "Democratic Republic of the Congo"], "COG": ["Republic of the Congo"], "KOR": ["South Korea"], "PRK": ["North Korea"], "RUS": ["Russia", "Soviet Union", "USSR"], "CZE": ["Czechia", "Czech Republic"], "NLD": ["Netherlands", "Dutch"], "TUR": ["Turkey", "Türkiye", "Ottoman"], "IRN": ["Iran", "Persia"], "MMR": ["Myanmar", "Burma"], "CIV": ["Ivory Coast", "Côte d'Ivoire"], "BGD": ["Bangladesh"], "JPN": ["Japan", "Tokyo"], "MNG": ["Mongol", "Mongolia"], "ITA": ["Italy", "Roman"], "ESP": ["Spain", "Spanish"], "PRT": ["Portugal", "Portuguese"], "FRA": ["France", "French"], "DEU": ["Germany", "German"], "EGY": ["Egypt", "Cairo"], "MEX": ["Mexico"], "BRA": ["Brazil"], "IDN": ["Indonesia", "Jakarta"], "PHL": ["Philippines", "Manila"], "NGA": ["Nigeria", "Lagos"], "VNM": ["Vietnam", "Viet Nam"], "KHM": ["Cambodia"], "LKA": ["Sri Lanka"], "NPL": ["Nepal"], "SAU": ["Saudi Arabia"], "ARE": ["UAE", "United Arab Emirates", "Dubai"], "SWE": ["Sweden"], "CHE": ["Switzerland"], "AUS": ["Australia"], "CAN": ["Canada"], "ARG": ["Argentina"], "TCD": ["Chad"]}
risky = {"Georgia", "Jordan", "Chad", "Turkey", "Guinea", "Niger", "Mali", "Oman", "Peru", "Cuba", "Iran", "Togo", "Monaco", "Jersey", "Dominica", "Malta", "Samoa", "US"}
films = json.load(open(R + "Each Dot Brand/website/tools/films.json")); content = json.load(open(R + "Each Dot Brand/website/tools/content.json"))
html = {"biggest-cities-in-the-world-1950-2035": "07 Biggest Cities Bar Race/film/film.html", "biggest-clothing-exporters-1980-2024": "07 Biggest Cities Bar Race/07B Clothing Exports Race/film/film.html", "biggest-empires-in-history": "07 Biggest Cities Bar Race/07C Empires Rise and Fall/film/film.html", "worst-air-pollution-by-country": "07 Biggest Cities Bar Race/07D Air Pollution Race/film/film.html", "biggest-religions-1900-2075": "07 Biggest Cities Bar Race/07E Religions by Followers/film/film.html", "when-every-country-became-independent": "07 Biggest Cities Bar Race/07F Independence by Year/film/film.html", "most-spoken-languages-2026": "07 Biggest Cities Bar Race/07G Most Spoken Languages/film/film.html"}
out = {}
for fm in films:
    s = fm["slug"]; txt = open(R + fm["srt"], encoding="utf-8").read() if fm.get("srt") else ""
    c = content.get(s, {}); txt += " " + json.dumps(c, ensure_ascii=False)
    data = open(R + html[s], encoding="utf-8").read() if s in html else ""
    hits = collections.Counter()
    for iso, d in C.items():
        for n in d["names"] | set(alias.get(iso, [])):
            if not n or len(n) < 3 and n != "US": continue
            pat = r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])"
            k = len(re.findall(pat, txt)) if n not in risky else 0
            q = len(re.findall(r"""["'>]""" + re.escape(n) + r"""["'<]""", data))
            if k or q: hits[iso] += k + q
    out[s] = sorted(hits, key=lambda i: -hits[i])
    print(s, len(out[s]), [C[i]["name"] for i in out[s]][:60])
RB = R + "07 Biggest Cities Bar Race/"
by2 = {}
for i, d in sorted(C.items(), key=lambda kv: kv[1]["pop"]):  # the most populous shape wins a shared code (Australia over Ashmore)
    if d["a2"] and d["a2"] != "-99": by2[d["a2"]] = i
if "TWN" in C: by2["tw"] = "TWN"
def jl(x): return json.load(open(RB + x, encoding="utf-8"))
data = {"biggest-cities-in-the-world-1950-2035": [c["iso2"] for c in jl("assets/data/race_data_1950.json")["cities"]],
        "biggest-clothing-exporters-1980-2024": [e["iso2"] for e in jl("07B Clothing Exports Race/assets/data/clothing_exports_1980_2024.json")["economies"]],
        "worst-air-pollution-by-country": [c["iso2"] for c in jl("07D Air Pollution Race/assets/data/pm25_10m_1990_2023.json")["countries"]],
        "when-every-country-became-independent": list(jl("07F Independence by Year/assets/data/iso2.json").values())}
miss = set()
for s_, codes in data.items():
    for a2 in codes:
        i = by2.get(a2.lower())
        if i and i not in out[s_]: out[s_].append(i)
        elif not i: miss.add(a2)
for s_ in out:
    if s_ in content and content[s_].get("series") == "bangladesh-explained" and "BGD" not in out[s_]: out[s_].insert(0, "BGD")
print("codes with no map shape:", sorted(miss))
for s_ in out: out[s_] = [i for i in out[s_] if i not in ("ALD", "ATC")]  # territories picked up by name only
used = {i for v in out.values() for i in v}
NICE = {"CHN": "China", "USA": "United States", "RUS": "Russia", "KOR": "South Korea", "PRK": "North Korea", "COD": "DR Congo", "COG": "Congo", "TWN": "Taiwan", "VNM": "Vietnam", "LAO": "Laos", "SYR": "Syria", "IRN": "Iran", "TZA": "Tanzania", "BOL": "Bolivia", "VEN": "Venezuela", "MDA": "Moldova", "FSM": "Micronesia", "CZE": "Czechia", "BRN": "Brunei", "CIV": "Ivory Coast", "SWZ": "Eswatini", "TUR": "Türkiye", "MKD": "North Macedonia", "GMB": "The Gambia", "BHS": "The Bahamas"}
for i, n in NICE.items():
    if i in C: C[i]["name"] = n
res = {"films": out, "c": {i: {"name": C[i]["name"], "lat": round(C[i]["lat"], 2), "lon": round(C[i]["lon"], 2)} for i in used}}
dst = sys.argv[1] if len(sys.argv) > 1 else R + "Each Dot Brand/website/tools/countries.json"
json.dump(res, open(dst, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(used), "countries ->", dst)
