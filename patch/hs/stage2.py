"""Stage 2: clean the raw facts, derive cargo, build sea routes and the seas. Writes hs_data.json + hs_report.txt."""
import json, collections, math

G = json.load(open("geo.json")); R = json.load(open("hs_raw.json")); PAIRS = json.load(open("hs_pairs.json"))
BY = {c["id"]: c for c in G}; NAME2ID = {c["n"]: c["id"] for c in G}
NEUTRAL = {"XK", "TW", "PS"}   # disputed: shown as "uncharted waters", never claimable

# ---------- climate ----------
MANUAL_CL = {"CV": {"BWh": 1}, "MT": {"Csa": 1}}
for k in ["BB", "GD", "KI", "MV", "MH", "MU", "FM", "NR", "PW", "LC", "VC", "WS", "SC", "TO", "TV"]: MANUAL_CL[k] = {"A": 1}
LABEL = {"Af": "rainforest", "Am": "monsoon", "Aw": "savanna", "As": "savanna", "A": "tropical",
         "BWh": "hot desert", "BWk": "cold desert", "BSh": "dry grassland", "BSk": "dry grassland",
         "Cfa": "warm and humid", "Cfb": "mild and rainy", "Cfc": "mild and rainy", "Csa": "Mediterranean", "Csb": "Mediterranean", "Csc": "Mediterranean",
         "Cwa": "warm, dry winter", "Cwb": "highland", "Cwc": "highland",
         "Dfa": "cold winter", "Dfb": "cold winter", "Dwa": "cold winter", "Dwb": "cold winter", "Dsa": "cold winter", "Dsb": "cold winter",
         "Dfc": "taiga", "Dfd": "taiga", "Dwc": "taiga", "Dwd": "taiga", "Dsc": "taiga", "Dsd": "taiga",
         "ET": "tundra", "EF": "ice cap"}
def labels(cl):
    t = collections.Counter()
    for z, v in cl.items(): t[LABEL[z]] += v
    return [(k, round(v, 2)) for k, v in t.most_common()]

# ---------- landform clean-up ----------
LF_DROP = {"Enugu Nigeria", "Punjab", "Grande Sertão Veredas National Park", "Cruach nam Miseag", "Laurentides", "Big Bend",
           "Iberian Peninsula", "Jabal as Sawdä’", "Jabal Bin Ghunaymah", "Crystal Mountain", "Tagant Region", "Hadhramaut", "Calabria"}
LF_FIX = {"Jabal Nafüsah": ("range", "Nafusa Mountains"), "Caatinga": ("scrub", "Caatinga"), "Kolyma Mountains": ("range", "Kolyma Mountains"),
          "Stanovoy Range": ("range", "Stanovoy Range"), "Canadian Shield": ("shield", "Canadian Shield"), "Vatnajökull": ("icecap", "Vatnajökull"),
          "Salar de Uyuni": ("saltflat", "Salar de Uyuni"), "Etosha pan": ("saltflat", "Etosha Pan"), "Makgadikgadi Pans": ("saltflat", "Makgadikgadi Pans"),
          "Great Salt Lake Desert": ("saltflat", "Great Salt Lake Desert"), "Southern Alps/Kā Tiritiri o te Moana": ("range", "Southern Alps"),
          "Pamir mountains": ("range", "Pamir Mountains"), "Taurus mountains": ("range", "Taurus Mountains"), "Naga hills": ("range", "Naga Hills"),
          "Kolyma mountains": ("range", "Kolyma Mountains"), "Tannu-Ola mountains": ("range", "Tannu-Ola Mountains"), "Moyen Atlas": ("range", "Middle Atlas"),
          "Ahag": ("range", "Ahaggar Mountains"), "Nullabor Plain": ("dryplain", "Nullarbor Plain"), "Hasa Plain": ("dryplain", "Hasa Plain"), "Serra da Mantiquiera": ("range", "Serra da Mantiqueira"),
          "Böhmerwald": ("range", "Bohemian Forest"), "Elburz Mountains": ("range", "Alborz Mountains"), "Selva": ("foothills", "Amazon rainforest edge (Selva)"),
          "Amazon basin": ("basin", "Amazon Basin"), "Congo basin": ("basin", "Congo Basin"), "Murray–Darling basin": ("basin", "Murray–Darling Basin"),
          "Kazakh Steppe": ("steppe", "Kazakh Steppe"), "Pontic-Caspian steppe": ("steppe", "Pontic–Caspian Steppe"), "Iwembere Steppe": ("steppe", "Iwembere Steppe"),
          "Maasai Steppe": ("steppe", "Maasai Steppe"), "Sahel": ("steppe", "Sahel"), "Serengeti": ("steppe", "Serengeti"), "Llanos": ("plain", "Llanos"),
          "Pampas": ("plain", "Pampas"), "Gran Chaco": ("plain", "Gran Chaco"), "Turan Depression": ("lowland", "Turan Lowland"),
          "Namib": ("desert", "Namib Desert"), "Sahara": ("desert", "Sahara"), "Taklamakan": ("desert", "Taklamakan Desert"), "Ténéré": ("desert", "Ténéré Desert"),
          "Kyzyl Kum": ("desert", "Kyzylkum Desert"), "An Nafud": ("desert", "Nafud Desert"), "Negev": ("desert", "Negev Desert"), "Rif": ("range", "Rif Mountains"),
          "Pindus": ("range", "Pindus Mountains"), "Harz": ("range", "Harz Mountains"), "Sudetes": ("range", "Sudetes Mountains"), "Drakensberg": ("range", "Drakensberg Mountains"),
          "Hardangervidda": ("plateau", "Hardangervidda"), "Qinling": ("range", "Qinling Mountains"), "Tian Shan": ("range", "Tian Shan Mountains"),
          "Karakoram": ("range", "Karakoram Mountains"), "Himalayas": ("range", "Himalayas"), "Alps": ("range", "Alps"), "Andes": ("range", "Andes")}
# a few Natural Earth features that are wrong for one country
LF_DROP_PAIR = set()

# ---------- river clean-up ----------
RV_RENAME = {"Amazonas": "Amazon", "Rhein": "Rhine", "Ertis": "Irtysh", "Al Furat": "Euphrates", "Firat": "Euphrates", "Dicle": "Tigris", "Tajo": "Tagus",
             "Duero": "Douro", "Bénoué": "Benue", "Sénégal": "Senegal", "Amu  Darya": "Amu Darya", "Syr  Darya": "Syr Darya", "Glma": "Glomma",
             "Zapadnaya Dvina": "Daugava", "Mountain Nile": "White Nile", "Albert Nile": "White Nile", "Victoria Nile": "White Nile", "Bahr el  Zeraf": "Bahr el Zeraf",
             "Rio Grande": "Rio Grande", "Godävari": "Godavari", "Tisa": "Tisza", "Mur": "Mur", "Lualaba": "Congo"}
RV_DROP = {"Dihang", "Tongtian", "Tuotuo", "Olenekskaya Protoka", "Rosetta Branch", "Damietta Branch", "Madison", "Irrawaddy Delta", "Mananantanana",
           "Ro Grande de Santiago", "Lek", "IJssel", "Waal", "Nederrijn", "Vorma", "Weir", "Barwon", "Ideriyn", "Shishhid Gol", "Grande", "Verde", "Red",
           "Coco", "San Juan", "Negro", "Kadéï", "Ouham", "Genale", "Setit", "Chixoy", "Digul", "Barito", "Purari", "Taieri", "Glma"}
RV_DROP_PAIR = {("IS", "Drau")}   # Natural Earth stray segment

def clean_lf(cid):
    out, seen = [], set()
    for x in R[cid]["lf"]:
        if x["n"] in LF_DROP or (cid, x["n"]) in LF_DROP_PAIR: continue
        k, n = LF_FIX.get(x["n"], (x["k"], x["n"]))
        if n in seen: continue
        seen.add(n); out.append({"k": k, "n": n, "share": x["share"], "sr": x["sr"]})
    return out
def clean_riv(cid):
    out = []
    for x in R[cid]["riv"]:
        n = x["n"]
        if n in RV_DROP or (cid, n) in RV_DROP_PAIR: continue
        n = RV_RENAME.get(n, n)
        if n not in out: out.append(n)
    if cid == "EG" and "Nile" not in out: out.insert(0, "Nile")
    return out[:3]
def clean_lk(cid):
    out = []
    for x in R[cid]["lk"]:
        if x["res"]: continue
        n = x["n"]; n = n if n.lower().startswith(("lake", "lago", "lac")) or " " in n and not n.endswith(("Nuur",)) else "Lake " + n
        n = {"Lake Great Salt": "Great Salt Lake", "Lake Eyre North": "Lake Eyre", "Lake General Carrera/Buenos Aires": "General Carrera Lake",
             "Lake Titicaca": "Lake Titicaca", "Lake Neagh": "Lough Neagh", "Lake Khövsgöl Nuur": "Lake Khövsgöl", "Khövsgöl Nuur": "Lake Khövsgöl",
             "Khyargas Nuur": "Lake Khyargas", "General Carrera/Buenos Aires": "General Carrera Lake"}.get(n, n)
        if n in ("Lake Georgian Bay", "Lake Saginaw Bay", "Georgian Bay", "Saginaw Bay"): continue
        out.append(n)
    return out[:3]

FOREST = {  # FAO: among the world's most forested countries
    "JP": "about two-thirds of Japan is forest", "FI": "about three-quarters of Finland is forest", "SE": "about two-thirds of Sweden is forest",
    "SR": "almost all of Suriname is rainforest", "GA": "almost all of Gabon is rainforest", "GY": "almost all of Guyana is rainforest",
    "LA": "most of Laos is forest", "KR": "most of South Korea is forested hills", "BT": "most of Bhutan is forest", "SI": "most of Slovenia is forest",
    "PG": "most of Papua New Guinea is rainforest", "SB": "most of the Solomon Islands is rainforest"}
SPICE = {  # checked one by one; only places famous for growing these spices
    "IN": "the world's biggest spice grower (pepper, cardamom, turmeric)", "ID": "the Maluku 'Spice Islands', home of nutmeg and cloves",
    "LK": "true cinnamon comes from Sri Lanka", "MG": "the world's biggest vanilla grower", "GD": "the 'Isle of Spice', famous for nutmeg",
    "VN": "the world's biggest black pepper grower", "TZ": "Zanzibar's clove farms", "GT": "the world's biggest cardamom exporter",
    "KM": "a major vanilla grower", "JM": "allspice was first grown here", "MX": "vanilla first came from Mexico",
    "IR": "grows most of the world's saffron", "BR": "a big black pepper grower", "MY": "pepper farms in Sarawak"}

# ---------- cargo ----------
def cargo(cid):
    c = BY[cid]; cl = MANUAL_CL.get(cid) or R[cid]["cl"]; lf = clean_lf(cid); pk = R[cid]["pk"]
    sh = lambda *zs: sum(cl.get(z, 0) for z in zs)
    rng = sorted([x for x in lf if x["k"] == "range"], key=lambda x: (x["sr"] if x["share"] >= .02 else 9, -x["share"]))
    rocky = [x for x in lf if x["k"] in ("plateau", "shield", "foothills")]
    plains = [x for x in lf if x["k"] in ("plain", "steppe", "lowland", "basin", "valley", "delta")]
    deserts = [x for x in lf if x["k"] == "desert"]; flats = [x for x in lf if x["k"] == "saltflat"]
    top_pk = pk[0] if pk else None
    out, why = {}, {}
    lvl = lambda v, a, b, c_: 3 if v >= a else 2 if v >= b else 1 if v >= c_ else 0
    # Fish: every coast
    if not c["ll"]:
        sea = R[cid]["sea"][0]["n"] if R[cid]["sea"] else "the sea"
        island = not c["b"]
        out["fish"] = 3 if island else 2
        why["fish"] = f"{'an island nation' if island else 'a coast'} on the {sea}" if not sea.startswith("the") else "a coast on the sea"
        if sea.startswith(("Strait", "Gulf", "Bay")) or "of" in sea.split()[0:2]: why["fish"] = f"{'an island nation' if island else 'a coast'} on the {sea}"
    # Timber: forest climates
    f = sh("Af", "Am", "Dfc", "Dfd", "Dwc", "Dwd", "Dsc") + .5 * sh("Dfb", "Dwb") + .3 * sh("Cfa") + .25 * sh("Cfb")
    t = lvl(f, .5, .3, .15)
    if cid in FOREST:
        out["timber"] = 3; why["timber"] = FOREST[cid]
    elif t:
        kinds = [("rainforest", sh("Af", "Am")), ("taiga (northern forest)", sh("Dfc", "Dfd", "Dwc", "Dwd", "Dsc")), ("cool, rainy forest", .25 * sh("Cfb") + .5 * sh("Dfb", "Dwb")), ("warm, humid forest", .3 * sh("Cfa"))]
        k = max(kinds, key=lambda x: x[1])[0]
        out["timber"] = t; why["timber"] = f"{k} climate"
    # Iron ore: mountains
    rs = sum(x["share"] for x in rng)
    hi = top_pk["m"] if top_pk else None
    if (rng and (hi is None or hi >= 1000 or rng[0]["sr"] <= 3)) or (hi and hi >= 2500):
        out["iron"] = 3 if rs >= .3 or (top_pk and top_pk["m"] >= 5000) else 2 if rs >= .1 or (top_pk and top_pk["m"] >= 3000) else 1
        why["iron"] = f"the {rng[0]['n']}, mountains" if rng else f"{top_pk['n']} ({top_pk['m']:,} m), mountains"
    # Stone: mountains and hills
    ss = rs + sum(x["share"] for x in rocky)
    if rng or rocky or (top_pk and top_pk["m"] >= 1000):
        out["stone"] = 3 if ss >= .4 else 2 if ss >= .12 or (top_pk and top_pk["m"] >= 2000) else 1
        src = (rng or rocky)
        low = src and src[0]["k"] == "range" and hi is not None and hi < 1000
        why["stone"] = (f"the {src[0]['n']}" + (", hills" if low else ", mountains" if src[0]["k"] == "range" else ", rocky uplands")) if src else f"{'mountains' if top_pk['m'] >= 1500 else 'hills'} up to {top_pk['m']:,} m ({top_pk['n']})"
    # Grain: grassland and farmland
    gscore = .7 * sh("BSk") + .5 * sh("BSh") + sh("Cfa", "Csa", "Csb", "Dfa", "Dwa") + .5 * sh("Dfb", "Dwb", "Cwa", "Aw") + .6 * min(1, sum(x["share"] for x in plains if x["k"] in ("plain", "steppe")))
    g = lvl(gscore, .6, .35, .2)
    if g and R[cid]["km2"] < 1000 and not [x for x in plains if x["k"] in ("plain", "steppe")]: g = 0
    if g:
        named = [x for x in plains if x["k"] in ("plain", "steppe") and x["share"] >= .05]
        out["grain"] = g
        if named: why["grain"] = f"the {named[0]['n']}, {'grassland' if named[0]['k'] == 'steppe' else 'plains'}"
        else:
            best = max([("dry grassland", .7 * sh("BSk") + .5 * sh("BSh")), ("farmland", sh("Cfa", "Csa", "Csb", "Dfa", "Dwa") + .5 * sh("Dfb", "Dwb", "Cwa")), ("savanna grassland", .5 * sh("Aw"))], key=lambda x: x[1])[0]
            why["grain"] = {"dry grassland": "dry grassland (steppe)", "farmland": "a farming climate (warm summers, enough rain)", "savanna grassland": "savanna grassland"}[best]
    # Salt and spice
    d = sh("BWh", "BWk")
    if cid in SPICE:
        out["spice"] = 3; why["spice"] = SPICE[cid]
    elif flats:
        out["spice"] = 3; why["spice"] = f"the {flats[0]['n']}, a salt flat"
    elif d >= .3 or (deserts and deserts[0]["share"] >= .2):
        out["spice"] = 3 if d >= .7 else 2 if d >= .45 else 1
        why["spice"] = f"the {deserts[0]['n']}, desert salt" if deserts else "desert salt pans"
    if R[cid]["km2"] < 1000:   # micro-states: small amounts only (fish excepted)
        for k in out:
            if k != "fish" and k not in ("spice",) or (k == "spice" and cid not in SPICE): out[k] = min(out[k], 1)
    if cid == "VA": out["stone"] = 1; why["stone"] = "Vatican Hill, one of the hills of Rome"
    if cid == "SM": out = {"stone": 1}; why = {"stone": "Mount Titano, the mountain San Marino is built on"}
    if not out:   # should be rare: give the strongest of grain/timber
        out["grain"] = 1; why["grain"] = f"{labels(cl)[0][0]} climate"
    return out, why

# ---------- sea routes ----------
coastal = {c["id"] for c in G if not c["ll"]} - NEUTRAL
land = {c["id"]: {NAME2ID[n] for n in c["b"] if n in NAME2ID} - NEUTRAL for c in G}
# borders the sea chart treats as sea crossings (Sri Lanka is an island; Spain's land border with Morocco is only at Ceuta and Melilla)
for x, y in [("LK", "IN"), ("ES", "MA")]: land[x].discard(y); land[y].discard(x)
HS_STRAITS = [("LK", "IN"), ("ES", "MA")]
seaset = {k: {s["n"] for s in R[k]["sea"]} for k in coastal}
dist = {}
for k, v in PAIRS.items():
    a, b = k.split("-"); dist[(a, b)] = dist[(b, a)] = v
SEA = collections.defaultdict(set)
for (a, b), d in dist.items():
    if a in coastal and b in coastal and a < b and b not in land[a] and d <= 450 and seaset[a] & seaset[b]:
        SEA[a].add(b); SEA[b].add(a)
for a in sorted(coastal):   # island nations: link to coasts within 1,100 km (up to 3); every coast gets at least 2 links
    near = sorted([(d, b) for (x, b), d in dist.items() if x == a and b in coastal and b not in land[a]])
    if not land[a]:
        for d, b in near[:3]:
            if d <= 1100: SEA[a].add(b); SEA[b].add(a)
    for d, b in near:
        if len(SEA[a]) + len(land[a]) >= 2 or d > 3000: break
        SEA[a].add(b); SEA[b].add(a)
for x, y in HS_STRAITS: SEA[x].add(y); SEA[y].add(x)
LONG = [("US", "RU", "across the Bering Strait"), ("BR", "SN", "across the Atlantic narrows"), ("CA", "IS", "past Greenland")]
for a, b, _ in LONG: SEA[a].add(b); SEA[b].add(a)
# make sure no coastal country is cut off from all others because PAIRS has a 30-degree window
missing = [a for a in coastal if not SEA[a] and not land[a]]

# ---------- seas (theatres) ----------
SEAS = {"africa": ("the African Sea", lambda c: c["m"] == "AF"), "europe": ("the European Sea", lambda c: c["m"] == "EU"),
        "asia": ("the Asian Sea", lambda c: c["m"] == "AS"), "americas": ("the Americas", lambda c: c["m"] in ("NA", "SA")),
        "south": ("the South Seas", lambda c: c["m"] == "OC" or c["sr"] == "South-Eastern Asia"), "world": ("the Seven Seas", lambda c: True)}
def links(a): return land[a] | SEA[a]
def components(ids):
    ids = set(ids); comps = []
    while ids:
        s = ids.pop(); comp = {s}; q = [s]
        while q:
            u = q.pop()
            for v in links(u):
                if v in ids: ids.discard(v); comp.add(v); q.append(v)
        comps.append(comp)
    return sorted(comps, key=len, reverse=True)
added = []
for key, (nm, f) in SEAS.items():
    ids = [c["id"] for c in G if f(c) and c["id"] not in NEUTRAL]
    for _ in range(40):
        comps = components(ids)
        if len(comps) == 1: break
        main = comps[0]; small = comps[1]
        best = min(((dist.get((a, b), 1e9), a, b) for a in small for b in main if a in coastal and b in coastal), default=None)
        if not best or best[0] > 5000:
            break
        d, a, b = best; SEA[a].add(b); SEA[b].add(a); added.append((key, a, b, d))

# ---------- output ----------
OUT = {}
for c in G:
    cid = c["id"]; cl = MANUAL_CL.get(cid) or R[cid]["cl"]
    cg, why = cargo(cid)
    OUT[cid] = {"cl": labels(cl)[:3], "kg": sorted(cl.items(), key=lambda x: -x[1])[:3],
                "lf": [(x["k"], x["n"]) for x in clean_lf(cid)[:5]], "riv": clean_riv(cid), "lk": clean_lk(cid),
                "pk": [(p["n"], p["m"]) for p in R[cid]["pk"][:1]], "sea": list(dict.fromkeys(s["n"] for s in R[cid]["sea"]))[:3],
                "cargo": cg, "why": why, "land": sorted(land[cid]), "searoute": sorted(SEA[cid] - land[cid]),
                "neutral": cid in NEUTRAL}
THEATRES = {k: {"n": nm, "ids": [c["id"] for c in G if f(c)]} for k, (nm, f) in SEAS.items()}
json.dump({"c": OUT, "seas": THEATRES, "added": added, "missing": missing}, open("hs_data.json", "w"), ensure_ascii=False, indent=0)

with open("hs_report.txt", "w") as fh:
    for c in sorted(G, key=lambda c: c["n"]):
        o = OUT[c["id"]]
        fh.write(f"{c['n']} ({c['id']}){' [NEUTRAL]' if o['neutral'] else ''}\n  climate: {o['cl']}\n  land: {o['lf']}\n  rivers: {o['riv']} lakes: {o['lk']} peak: {o['pk']} sea: {o['sea']}\n")
        fh.write("  cargo: " + "; ".join(f"{k}{'★'*v} ← {o['why'][k]}" for k, v in o["cargo"].items()) + "\n")
        fh.write(f"  land links: {o['land']}  sea routes: {o['searoute']}\n")
    fh.write(f"\nadded to join seas: {added}\nmissing: {missing}\n")
print("added", added); print("missing", missing)
cnt = collections.Counter(k for o in OUT.values() for k in o["cargo"]); print(cnt)
for k, (nm, f) in SEAS.items(): print(k, len(THEATRES[k]["ids"]), len(components([i for i in THEATRES[k]["ids"] if i not in NEUTRAL])))
