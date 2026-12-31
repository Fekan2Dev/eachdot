"""Writes tables, follow-up questions and entity links into content.json, and the open-licence CSV files into /data.
Tables are computed from each race's own data file, never typed by hand. Run once per data change, then build_pages.py."""
import csv, json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
WEB = Path(__file__).resolve().parent.parent
R = WEB.parent.parent / "07 Biggest Cities Bar Race"
C = json.loads((WEB / "tools/content.json").read_text())
J = lambda p: json.loads((R / p).read_text())
r1 = lambda v, d=1: str(Decimal(str(v)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP))
DATA = WEB / "data"; DATA.mkdir(exist_ok=True)

def write_csv(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)

# ---- cities
c = J("assets/data/race_data_1950.json"); Y = ["1950", "2000", "2026", "2035"]
top = {y: sorted([x for x in c["cities"] if x["pop"].get(y)], key=lambda x: -x["pop"][y])[:10] for y in Y}
cities = {"title": "The 10 biggest cities in 1950, 2000, 2026 and 2035", "head": ["Rank", "1950", "2000", "2026*", "2035*"],
  "rows": [[str(i + 1)] + [f'{top[y][i]["show"]} {r1(top[y][i]["pop"][y] / 1000)} M' for y in Y] for i in range(10)],
  "note": "Population of the urban area, in millions. *Projections. United Nations, World Urbanization Prospects: The 2018 Revision (CC BY 3.0 IGO).",
  "csv": "biggest-cities-1950-2035.csv", "license": "https://creativecommons.org/licenses/by/3.0/igo/", "coverage": "1950/2035",
  "dataset": "Population of 24 of the world's biggest cities, every year from 1950 to 2035",
  "dataset_desc": "Yearly population of the urban areas that appear in the Each Dot biggest cities race, 1950 to 2035, in thousands. United Nations estimates to 2018 and projections from 2019, from World Urbanization Prospects: The 2018 Revision."}
write_csv(cities["csv"], ["city", "country", "year", "population_thousands", "type"],
          [[x["show"], x["country"], y, r1(x["pop"][str(y)], 0), "estimate" if y <= 2018 else "projection"] for x in c["cities"] for y in c["years"] if x["pop"].get(str(y))])
# ---- clothing
e = J("07B Clothing Exports Race/assets/data/clothing_exports_1980_2024.json"); Y = ["1980", "2000", "2024"]
top = {y: sorted([x for x in e["economies"] if x["exp"].get(y)], key=lambda x: -x["exp"][y])[:10] for y in Y}
cloth = {"title": "The 10 biggest clothing exporters in 1980, 2000 and 2024", "head": ["Rank"] + Y,
  "rows": [[str(i + 1)] + [f'{top[y][i]["show"]} ${r1(top[y][i]["exp"][y] / 1000)}B' for y in Y] for i in range(10)],
  "note": "Clothing exports to the world, in billions of US dollars at current prices. World Trade Organization. Germany in 1980 is West Germany."}
# ---- air
p = J("07D Air Pollution Race/assets/data/pm25_10m_1990_2023.json")
r = sorted([x for x in p["countries"] if 2023 in x["big"]], key=lambda x: -x["pm"]["2023"])
nm = lambda x: {"UAE": "United Arab Emirates"}.get(x["show"], x["show"])
air = {"title": "The worst and cleanest air in 2023", "head": ["Rank", "Worst air", "PM2.5", "Cleanest air", "PM2.5"],
  "rows": [[str(i + 1), nm(r[i]), r1(r[i]["pm"]["2023"]), nm(r[-1 - i]), r1(r[-1 - i]["pm"]["2023"])] for i in range(10)],
  "note": "Yearly average PM2.5 in µg/m³, countries of 10 million people or more. The WHO guideline is 5. Global Burden of Disease Study 2023 (IHME), via the World Bank."}
# ---- religions
g = J("07E Religions by Followers/assets/data/wcd_religions_1900_2075.json"); ix = [g["years"].index(y) for y in (1900, 2000, 2026, 2075)]
rel_names = [("christians", "Christians"), ("muslims", "Muslims"), ("hindus", "Hindus"), ("nonreligious", "No religion"), ("buddhists", "Buddhists"),
             ("chinese_folk", "Chinese folk religion"), ("ethnoreligionists", "Ethnic religions"), ("new_religionists", "New religions"), ("sikhs", "Sikhs"), ("jews", "Jews")]
f = lambda v: f"{r1(v / 1e9, 2)} B" if v >= 1e9 else (f"{r1(v / 1e6, 0)} M" if v >= 1e8 else f"{r1(v / 1e6)} M")
relig = {"title": "The 10 biggest religious groups in 1900, 2000, 2026 and 2075", "head": ["Group", "1900", "2000", "2026", "2075*"],
  "rows": [[n] + [f(g["data"][k][i]) for i in ix] for k, n in rel_names],
  "note": "Followers. *Projection; other forecasters differ. Status of Global Christianity 2026, World Christian Database (Brill)."}
# ---- independence
i = list(csv.DictReader(open(R / "07F Independence by Year/assets/data/independence_un193.csv")))
by = defaultdict(list); [by[x["year"]].append(x["country"]) for x in i if x["year"]]
FULL = {"DRC": "Democratic Republic of the Congo"}
busiest = sorted(by, key=lambda y: (-len(by[y]), y))[:7]
indep = {"title": "The busiest years for independence", "head": ["Year", "Countries", "Which ones"],
  "rows": [[y, str(len(by[y])), ", ".join(FULL.get(n, n) for n in by[y])] for y in sorted(busiest + ["2011"], key=int)],
  "note": "Counts today's 193 UN member states, by the independence date in the CIA World Factbook. South Sudan, the newest, is added for comparison.",
  "csv": "independence-year-193-countries.csv", "license": "https://creativecommons.org/publicdomain/mark/1.0/", "coverage": "1776/2011",
  "dataset": "Year of independence of all 193 UN member states",
  "dataset_desc": "The year each of the 193 United Nations member states became independent and the state it became independent from, read from the CIA World Factbook. The 21 states that already existed before 1776 have no year."}
write_csv(indep["csv"], ["country", "year_of_independence", "independent_from"], [[FULL.get(x["country"], x["country"]), x["year"] or "before 1776", x["from"]] for x in i])
# ---- empires
m = J("07C Empires Rise and Fall/assets/data/empires_600bce_1999.json"); peaks = []
STAGES = {"Russia (civil war)", "Tsardom of Russia"}
yr = lambda y: f"{-y} BCE" if y < 0 else str(y)
for x in m["empires"]:
    v = [(a, k + m["from"]) for k, a in enumerate(x["area"]) if a]
    if v:
        a, y = max(v, key=lambda t: (t[0], -t[1])); peaks.append((a, y, x["name"]))
peaks.sort(reverse=True)
best = [q for q in peaks if q[2] not in STAGES][:8]
emp = {"title": "The biggest empires by land area", "head": ["Rank", "Empire", "Largest area", "Year"],
  "rows": [[str(k + 1), n, f"{r1(a)} M km²", yr(y)] for k, (a, y, n) in enumerate(best)],
  "note": "Land area at its largest, in millions of square kilometres. The Tsardom of Russia and the civil war years are counted with the Russian Empire. Seshat Cliopatria maps (CC BY 4.0).",
  "csv": "biggest-empires-peak-area.csv", "license": "https://creativecommons.org/licenses/by/4.0/", "coverage": "-0599/1999",
  "dataset": "Largest land area of empires, 600 BCE to 1999",
  "dataset_desc": "The largest land area, and the year it was reached, of each empire in the Each Dot biggest empires race. Measured from the Cliopatria maps of the Seshat Global History Databank (Bennett et al., Scientific Data, 2025)."}
write_csv(emp["csv"], ["empire", "largest_area_million_km2", "year"], [[n.replace("/", " / "), r1(a, 3), y] for a, y, n in peaks])
# ---- languages
l = list(csv.DictReader(open(R / "07G Most Spoken Languages/assets/data/ethnologue2026.csv")))[:10]
lang = {"title": "The 10 most spoken languages in 2026", "head": ["Rank", "Language", "Native", "Learned later", "Total"],
  "rows": [[x["total_rank"], x["language"], x["l1_m"] + " M", x["l2_m"] + " M", (r1(int(x["total_m"]) / 1000, 2) + " B") if int(x["total_m"]) >= 1000 else x["total_m"] + " M"] for x in l],
  "note": "Speakers, rounded, so parts may not add up exactly. Ethnologue 2026, which counts Hindi and Urdu, Mandarin and Cantonese, and each spoken Arabic separately."}

TABLES = {"biggest-cities-in-the-world-1950-2035": cities, "biggest-clothing-exporters-1980-2024": cloth, "worst-air-pollution-by-country": air,
          "biggest-religions-1900-2075": relig, "when-every-country-became-independent": indep, "biggest-empires-in-history": emp, "most-spoken-languages-2026": lang}

QA = {
"bangladesh-parliament-louis-kahn": [
 ["Who designed Bangladesh's parliament building?", "The American architect Louis Kahn, from 1962. Bengali architect Muzharul Islam was given the job first and passed it on because he wanted a world master. Kahn had taught at Yale."],
 ["Why does the building have big circles and triangles?", "They are openings in an outer wall that takes the sun and the rain and lets air move through. Kahn had studied Roman ruins, with thick walls, deep shadow and no glass."],
 ["What are the white lines on the concrete?", "Strips of white marble. The concrete was placed by hand, about five feet at a time, and every pour left a rough seam. Kahn covered each seam with marble."],
 ["How long did the parliament take to build?", "It was designed from 1962 and opened in 1982. War stopped the work in 1971, and Kahn died in 1974 with the building about three-quarters done."]],
"dhaka-city-of-mosques": [
 ["How many mosques are there in Dhaka?", "At least 6,000, or around 20 in every square kilometre. Istanbul has about 3,500 and Jakarta 3,900."],
 ["Which country has the most mosques?", "Indonesia, with about 740,000. Bangladesh has about 350,000 but is 13 times smaller, so it has more mosques for its size: more than two in every square kilometre."],
 ["What is the oldest mosque in Dhaka?", "Binat Bibi Mosque, from around 1456."],
 ["Why does Dhaka have so many mosques?", "The Mughals made Dhaka the capital of Bengal in 1610, and governors and merchants each built their own. With five prayers a day on foot, every neighbourhood needed one nearby."]],
"dhaka-rickshaw-history": [
 ["Where was the rickshaw invented?", "In Japan, around 1869. It was called the jinrikisha, the human-powered vehicle. It reached Calcutta around 1900 and Chittagong in 1919."],
 ["When did cycle rickshaws come to Dhaka?", "In the 1930s and 1940s. Dhaka had 37 in 1941 and close to 300,000 by the end of the century."],
 ["Why are Dhaka's rickshaws painted?", "From the 1950s, painters trained on cinema billboards decorated them with film stars, birds, flowers and the Taj Mahal. UNESCO listed the art as heritage of humanity in 2023."],
 ["What is a Banglar Tesla?", "It is Dhaka's nickname for the battery-powered rickshaw. It is faster and lighter work, but it is unlicensed. A court ordered them off the roads in 2024, and the order was paused after drivers protested."]],
"paharpur-somapura-mahavihara": [
 ["Who built Somapura Mahavihara?", "King Dharmapala of the Pala dynasty, about 1,200 years ago. Clay seals found in the ruins carry its name, which means the Great Monastery."],
 ["How big is the monastery at Paharpur?", "Its square runs about 280 metres a side, with 177 cells around a cross-shaped temple. It is the second-largest Buddhist monastery south of the Himalayas, after Vikramashila in India."],
 ["Why are there Hindu stories on a Buddhist temple?", "Of the 63 stone sculptures around its base, all but one tell Hindu stories. A copper plate from the year 479 also says a Jain monastery stood there first."],
 ["What did the top of the temple look like?", "Nobody knows. One scholar sees a stupa, another a tall tower and a third five spires."]],
"sundarbans-largest-mangrove-forest": [
 ["Where is the Sundarbans?", "Across India and Bangladesh, on the Bay of Bengal. It covers about 10,000 square kilometres, and Bangladesh holds 60% of it."],
 ["How many tigers live in the Sundarbans?", "Bangladesh's 2024 census counted 125 adult Royal Bengal tigers on its side of the forest. They swim 5 to 10 kilometres across tidal channels."],
 ["Why did honey collectors wear masks on the back of their heads?", "Tigers attack from behind. In 1986 forest officers gave workers over 2,500 masks of human faces. For three years nobody wearing one was killed, until the tigers learned the faces never blinked."],
 ["How do mangroves protect people from cyclones?", "They break the energy of the water step by step. In Cyclone Sidr in 2007, 100 metres of forest cut wave height by 13 to 66% and slowed the surge by up to 92%."]],
"dhaka-muslin-history": [
 ["Why was Dhaka muslin so fine?", "It was spun from Phuti Karpas, a cotton that grew only along local rivers, before dawn and at dusk when the air was damp enough to keep the thread from snapping. Its yarn count reached 800 to 1,200, against 40 to 80 in shirts today."],
 ["Were weavers' thumbs cut off?", "That is an online myth. The records point to trade law: the Calico Acts of 1700 and 1721, then British duties of 37 to 44% on muslin after 1813."],
 ["Is Dhaka muslin still made?", "It is being revived. In 2014 researchers matched wild river cotton to museum samples by DNA and brought back 300 to 500 count hand spinning. One piece still takes months."],
 ["What is the difference between muslin and Jamdani?", "Jamdani is the patterned weaving that survived near Dhaka and joined UNESCO's heritage list in 2013. Plain Dhaka muslin was lost in the 1800s."]],
"bangladesh-flag-circle-off-centre": [
 ["What are the exact proportions of Bangladesh's flag?", "A flag 10 feet long is 6 feet wide, and the red circle has a radius of 2 feet. Its centre sits 4½ feet from the pole, not 5."],
 ["What do the colours of Bangladesh's flag mean?", "Green is usually read as the land. Red is read as the rising sun and the blood of 1971."],
 ["Why was the map removed from Bangladesh's flag?", "The first version, raised on 2 March 1971, had a yellow map inside the red circle. Quamrul Hassan redrew it in January 1972 without the map. One reason given is that a map is hard to get right on both sides of the cloth."],
 ["Which other flags are off-centre?", "Greenland's circle sits even closer to the pole. Palau's moon and the Nordic crosses are shifted too. Japan's sun has been exactly in the middle by law since 1999."]],
"bangladesh-taka-banknote-design": [
 ["When was the first taka note issued?", "On 4 March 1972. There were two notes, a 1 and a 100, and both were printed in India because Bangladesh had no press of its own."],
 ["Where does the word taka come from?", "From tanka, a stamped silver coin. Pakistani notes in East Pakistan already gave their value in Bengali as taka before 1971."],
 ["What is on the new 2025 taka notes?", "Historical and archaeological architecture, with no portrait on any note. The 20 shows Kantajew Temple and Paharpur, the 100 the Sixty Dome Mosque and the Sundarbans, and the 1,000 the National Martyrs' Memorial and the Parliament."],
 ["Did Bangladesh have a plastic banknote?", "Yes, a 10 taka note in 2000 with a clear window shaped like a water lily. The ink wore off, and paper was back by 2002."],
 ["Are old Bangladeshi coins still legal money?", "Yes. No Bangladeshi coin has ever been withdrawn as money, so every poisha still counts."]],
"ahsan-manzil-history": [
 ["Who built Ahsan Manzil?", "Khwaja Abdul Ghani. His father, Khwaja Alimullah, bought the riverside site from French traders in 1830. Work on the new palace began in 1859, and Ghani named it after his son, Ahsanullah."],
 ["Why is Ahsan Manzil pink?", "The restorers coloured the plaster to bring the original pink back. On an earlier project they had seen fresh lime plaster lose its rosy colour within a year in the monsoon."],
 ["When did Dhaka first get electric street lights?", "On 7 December 1901, when an official pressed a switch at Ahsan Manzil and the city's main roads lit up. By 1910 Dhaka still had 458 kerosene lamps, 56 more than in 1900."],
 ["Can you visit Ahsan Manzil?", "It has been a museum since 1992. Inside are rooms arranged from photographs taken in 1904 and a painting of the 1901 ceremony."]],
"dhaka-elephant-road-history": [
 ["What do Hatirpool and Hatirjheel mean?", "Hatirpool means Elephant's Bridge and Hatirjheel means Elephant's Lake. People say the bridge was on the elephants' way and the lake was their bathtub."],
 ["Why were elephants kept in Dhaka?", "Dhaka is where wild elephants were trained. An elephant could carry loads, pull heavy things and carry important people. In 1876 about 130 of them walked in from hills 200 miles away."],
 ["How many elephants lived in Dhaka?", "Up to 300, by the count Reginald Heber recorded on his visit in 1824."],
 ["Are there still elephants in Dhaka?", "The herds are long gone. What is left is the names on the map: Elephant Road, Hatirpool, Hatirjheel and Hatir Ghat."]],
"journey-of-a-dot": [
 ["How old is the red dot in El Castillo cave?", "The red dot in El Castillo cave in Spain is at least 40,800 years old. That is a minimum age, and nobody knows who left it there. A hand stencil in the same cave is at least 37,300 years old."],
 ["Why does an hour have 60 minutes?", "Because Babylon counted in sixties, and we still divide the hour that way. Clocks that show minutes came much later."],
 ["Was zero once written as a dot?", "Yes. The Bakhshali manuscript writes zero as a dot, and that dot grew into the zero we use today. The manuscript's date is disputed, so we don't call it the first zero."],
 ["How did John Snow link cholera to a water pump?", "In London in 1854, Dr John Snow marked cholera deaths on a map, and they gathered around the Broad Street pump. He already suspected the water before he drew it."],
 ["What is the pale blue dot?", "The pale blue dot is Earth, photographed by Voyager 1 on 14 February 1990. From that far away, the whole planet is one small dot."]],
"biggest-cities-in-the-world-1950-2035": [
 ["What is the biggest city in the world in 2026?", "Tokyo, with 37.0 million people, by the UN's 2018 projection. Delhi is second with 35.5 million. The UN's 2025 revision counts from satellite maps instead and puts Jakarta first, with 41.9 million."],
 ["When will Delhi pass Tokyo?", "Around 2028, by the UN's 2018 projection. Delhi reaches 43.3 million in 2035, against 36.0 million in Tokyo."],
 ["How big is Dhaka compared with other cities?", "Dhaka entered the top 10 in 2017 and is fourth in 2026 with 25.4 million people, by the UN's 2018 projection. The 2025 revision puts it second, with 36.6 million."]],
"biggest-clothing-exporters-1980-2024": [
 ["Is Bangladesh the second-largest clothing exporter?", "Yes. In 2024 Bangladesh exported $38.5 billion of clothing, behind China ($165.2 billion) and ahead of Vietnam ($33.9 billion)."],
 ["When did China become the biggest clothing exporter?", "In 1994, when it passed Hong Kong. It has led every year since."],
 ["Who was the biggest clothing exporter in 1980?", "Hong Kong, with $5.0 billion, followed by Italy with $4.6 billion. Bangladesh was 75th, with $2 million."]],
"biggest-empires-in-history": [
 ["Was the British Empire bigger than the Mongol Empire?", "Yes, by land area. The British Empire reached 29.1 million km² in 1918 and the Mongol Empire 27.4 million km² in 1279."],
 ["What was the third-biggest empire?", "On these maps, the Soviet Union, at 24.6 million km² in 1946, ahead of the Russian Empire at 23.1 million km² in 1900."],
 ["How is the size of an empire measured?", "We measured the land area drawn on the Cliopatria maps, year by year. Lists differ because historians draw old borders differently."]],
"worst-air-pollution-by-country": [
 ["Which country has the worst air in the world?", "Among countries of 10 million people or more, Saudi Arabia in 2023, at 73.5 µg/m³ of PM2.5. Bangladesh was second and Nigeria third."],
 ["Which country has the cleanest air?", "Among countries of 10 million people or more, Sweden in 2023, at 5.3 µg/m³. That is still just above the WHO guideline of 5."],
 ["What is a safe level of PM2.5?", "The World Health Organization's guideline is a yearly average of 5 µg/m³. No country of 10 million people or more met it in any year from 1990 to 2023."]],
"biggest-religions-1900-2075": [
 ["What is the biggest religion in the world?", "Christianity, with 2.67 billion followers in 2026, or 32.2% of all people. Islam is second with 2.11 billion, or 25.4%."],
 ["Will Islam become the biggest religion?", "Forecasts differ. The World Christian Database keeps Christians ahead in 2075, at 3.68 billion against 3.42 billion Muslims. Pew projects more Muslims than Christians by 2035."],
 ["How many people have no religion?", "912 million in 2026, up from 3.3 million in 1900."]],
"when-every-country-became-independent": [
 ["What is the newest country in the world?", "South Sudan, which became independent from Sudan on 9 July 2011."],
 ["In which year did the most countries become independent?", "1960, with 18 countries, 17 of them in Africa. The next busiest was 1991, with 17, as the Soviet Union and Yugoslavia broke up."],
 ["How many countries became independent from the United Kingdom?", "60 of today's 193 UN member states."]],
"most-spoken-languages-2026": [
 ["Is English or Mandarin spoken by more people?", "English, if you count learners: 1.49 billion against 1.18 billion. By native speakers alone Mandarin leads, with 988 million against 372 million."],
 ["How many people speak Bengali?", "274 million, which makes it the seventh most spoken language. 234 million grew up with it."],
 ["Which language has no native speakers but is in the top 10?", "Standard Arabic. 335 million people use it, and all of them learned it on top of a spoken Arabic."]],
}
E = lambda *t: [{"name": n, "wiki": w, "q": q} for n, w, q in t]
ABOUT = {
"bangladesh-parliament-louis-kahn": E(("Jatiya Sangsad Bhaban","Jatiya_Sangsad_Bhaban","Q497536"),("Louis Kahn","Louis_Kahn","Q210134"),("Muzharul Islam","Muzharul_Islam","Q6944447")),
"dhaka-city-of-mosques": E(("Dhaka","Dhaka","Q1354"),("Mosque","Mosque","Q32815"),("Star Mosque","Star_Mosque","Q2993411"),("Baitul Mukarram","Baitul_Mukarram","Q804009")),
"dhaka-rickshaw-history": E(("Cycle rickshaw","Cycle_rickshaw","Q1362895"),("Rickshaw","Rickshaw","Q182634"),("Rickshaw painting of Bangladesh","Rickshaw_painting_of_Bangladesh","Q7332003"),("Dhaka","Dhaka","Q1354")),
"paharpur-somapura-mahavihara": E(("Somapura Mahavihara","Somapura_Mahavihara","Q305044"),("Dharmapala of Bengal","Dharmapala_of_Bengal","Q3183804"),("Pala Empire","Pala_Empire","Q668412")),
"sundarbans-largest-mangrove-forest": E(("Sundarbans","Sundarbans","Q4526"),("Bengal tiger","Bengal_tiger","Q80952"),("Mangrove forest","Mangrove_forest","Q1817834"),("Cyclone Sidr","Cyclone_Sidr","Q245541")),
"dhaka-muslin-history": E(("Muslin","Muslin","Q725457"),("Phuti karpas","Phuti_karpas","Q131577776"),("Jamdani","Jamdani","Q6127877"),("East India Company","East_India_Company","Q83164")),
"bangladesh-flag-circle-off-centre": E(("Flag of Bangladesh","Flag_of_Bangladesh","Q127179"),("Quamrul Hassan","Quamrul_Hassan","Q3350235")),
"bangladesh-taka-banknote-design": E(("Bangladeshi taka","Bangladeshi_taka","Q194453"),("Bangladesh Bank","Bangladesh_Bank","Q806532")),
"ahsan-manzil-history": E(("Ahsan Manzil","Ahsan_Manzil","Q402937"),("Khwaja Ahsanullah","Khwaja_Ahsanullah","Q6403418"),("Nawab of Dhaka","Nawab_of_Dhaka","Q6982777")),
"dhaka-elephant-road-history": E(("Elephant Road, Dhaka","New_Elephant_road","Q16874962"),("Hatirjheel","Hatirjheel","Q15055383"),("Asian elephant","Asian_elephant","Q133006"),("Reginald Heber","Reginald_Heber","Q3271284")),
"journey-of-a-dot": E(("Cave of El Castillo","Cave_of_El_Castillo","Q770666"),("Ljubljana Marshes Wheel","Ljubljana_Marshes_Wheel","Q6660938"),("Louis Braille","Louis_Braille","Q93182"),("1854 Broad Street cholera outbreak","1854_Broad_Street_cholera_outbreak","Q2035019"),("Pale Blue Dot","Pale_Blue_Dot","Q474472")),
"biggest-cities-in-the-world-1950-2035": E(("List of largest cities","List_of_largest_cities","Q1496553"),("Tokyo","Tokyo","Q1490"),("Delhi","Delhi","Q1353"),("Jakarta","Jakarta","Q3630")),
"biggest-clothing-exporters-1980-2024": E(("Clothing industry","Clothing_industry","Q11828862"),("Textile industry in Bangladesh","Textile_industry_in_Bangladesh","Q4855422"),("World Trade Organization","World_Trade_Organization","Q7825")),
"biggest-empires-in-history": E(("List of largest empires","List_of_largest_empires","Q478024"),("British Empire","British_Empire","Q8680"),("Mongol Empire","Mongol_Empire","Q12557")),
"worst-air-pollution-by-country": E(("Air pollution","Air_pollution","Q131123"),("Particulate matter","Particulate_matter","Q498957"),("World Health Organization","World_Health_Organization","Q7817")),
"biggest-religions-1900-2075": E(("List of religious populations","List_of_religious_populations","Q3445429"),("Christianity","Christianity","Q5043"),("Islam","Islam","Q432"),("Hinduism","Hinduism","Q9089")),
"when-every-country-became-independent": E(("Independence","Independence","Q37055"),("Member states of the United Nations","Member_states_of_the_United_Nations","Q160016")),
"most-spoken-languages-2026": E(("List of languages by total number of speakers","List_of_languages_by_total_number_of_speakers","Q1394450"),("Mandarin Chinese","Mandarin_Chinese","Q9192"),("English language","English_language","Q1860")),
}
assert set(QA) == set(ABOUT) == set(C), set(C) ^ set(QA)
for s in C:
    C[s]["qa"] = [{"q": q, "a": a} for q, a in QA[s]]
    C[s]["about"] = ABOUT[s]
    if s in TABLES:
        C[s]["table"] = TABLES[s]
(WEB / "tools/content.json").write_text(json.dumps(C, ensure_ascii=False, indent=1))
for s, t in TABLES.items():
    print("\n" + t["title"], "\n", " | ".join(t["head"])); [print(" ", " | ".join(x)) for x in t["rows"]]
