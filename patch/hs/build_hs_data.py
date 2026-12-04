"""Build High Seas geography data for Atlas Explorers (v71).

Inputs (all downloaded into /home/claude/ne and /home/claude/kg):
  Natural Earth 10m/50m layers (public domain)
  Koppen-Geiger map from Rubel et al. (via the kgcpy package)
Output: hs_geo.json (per-country facts) and hs_report.txt (for checking by eye)
"""
import json, math, collections, sys
import numpy as np
from PIL import Image
import shapely
from shapely.geometry import shape, Point, MultiPolygon, Polygon
from shapely.ops import transform, unary_union, nearest_points
from pyproj import Transformer, Geod

NE = "/home/claude/ne/"
Image.MAX_IMAGE_PIXELS = None
geod = Geod(ellps="WGS84")
EA = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True).transform  # equal area
def area_km2(g): return transform(EA, g).area / 1e6 if not g.is_empty else 0.0
def gdist(a, b):
    """Geodesic km between the nearest points of two lon/lat geometries (approximate nearest)."""
    p, q = nearest_points(a, b)
    return geod.inv(p.x, p.y, q.x, q.y)[2] / 1000

GEO = json.load(open("geo.json"))
GEO_BY = {c["id"]: c for c in GEO}
NAME2ID = {c["n"]: c["id"] for c in GEO}

# ---------- country shapes ----------
adm = json.load(open(NE + "ne_10m_admin_0_countries.geojson"))
feat = collections.defaultdict(list)
for f in adm["features"]:
    p = f["properties"]
    code = next((p[k] for k in ("ISO_A2_EH", "ISO_A2", "WB_A2") if p.get(k) and p[k] != "-99"), None)
    if code in GEO_BY: feat[code].append(shape(f["geometry"]))
SHP = {}
for cid, gs in feat.items():
    g = max(gs, key=lambda x: x.area) if len(gs) > 1 else gs[0]   # main feature only (drops Clipperton, Coral Sea Is. etc.)
    if cid == "KZ": g = unary_union(gs)
    parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    main = max(parts, key=lambda x: x.area)
    # drop far-flung overseas parts (French Guiana, Reunion, Caribbean Netherlands, Hawaii...)
    keep = [x for x in parts if x is main or gdist(main, x) < 3000]
    SHP[cid] = unary_union(keep)
SIMP = {k: v.simplify(0.02, preserve_topology=True) for k, v in SHP.items()}
AREA = {k: area_km2(v) for k, v in SIMP.items()}

# ---------- climate ----------
kg = np.array(Image.open("/home/claude/kg/x/kgcpy/kmz_int_reshape.png"))
H, W = kg.shape
ZONES = "Af Am As Aw BSh BSk BWh BWk Cfa Cfb Cfc Csa Csb Csc Cwa Cwb Cwc Dfa Dfb Dfc Dfd Dsa Dsb Dsc Dsd Dwa Dwb Dwc Dwd EF ET Ocean".split()
def climate(cid):
    g = SHP[cid]; x0, y0, x1, y1 = g.bounds
    c0, c1 = int((x0 + 180) * W / 360), int((x1 + 180) * W / 360) + 1
    r0, r1 = int((90 - y1) * H / 180), int((90 - y0) * H / 180) + 1
    n = (c1 - c0) * (r1 - r0); st = max(1, int(math.sqrt(n / 250000)))
    cols = np.arange(c0, c1, st); rows = np.arange(r0, r1, st)
    xx, yy = np.meshgrid((cols + .5) * 360 / W - 180, 90 - (rows + .5) * 180 / H)
    inside = shapely.contains_xy(g, xx, yy)
    rr, cc = np.meshgrid(rows, cols, indexing="ij")
    vals = kg[rr[inside] % H, cc[inside] % W]; wts = np.cos(np.radians(yy[inside]))
    land = vals != 32
    if land.sum() < 3:   # tiny islands: look round the shape for land pixels
        pt = g.representative_point(); cx, cy = int((pt.x + 180) * W / 360), int((90 - pt.y) * H / 180)
        win = kg[max(0, cy - 20):cy + 21, max(0, cx - 20):cx + 21].ravel()
        win = win[win != 32]
        if not len(win): return {}
        vals, wts, land = win, np.ones(len(win)), np.ones(len(win), bool)
    tot = collections.Counter()
    for v, w in zip(vals[land], wts[land]): tot[ZONES[v - 1]] += w
    s = sum(tot.values())
    return {k: round(v / s, 3) for k, v in tot.most_common() if v / s >= .01}

# ---------- landforms ----------
reg = json.load(open(NE + "ne_10m_geography_regions_polys.geojson"))["features"]
KEEP = {"Range/mtn": "range", "Plateau": "plateau", "Desert": "desert", "Plain": "plain", "Basin": "basin", "Tundra": "tundra",
        "Lowland": "lowland", "Delta": "delta", "Valley": "valley", "Wetlands": "wetland", "Foothills": "foothills", "Depression": "depression"}
REG = []
for f in reg:
    p = f["properties"]
    if p["FEATURECLA"] in KEEP:
        g = shape(f["geometry"]).buffer(0).simplify(0.02)
        REG.append((KEEP[p["FEATURECLA"]], p["NAME_EN"] or p["NAME"], g, area_km2(g), p["SCALERANK"]))
def landforms(cid):
    g = SIMP[cid]; out = []
    for kind, name, rg, ra, sr in REG:
        if not g.bounds or not rg.intersects(g): continue
        ov = area_km2(rg.intersection(g))
        if ov >= 1500 and (ov >= .05 * AREA[cid] or ov >= .25 * ra) or (ov >= 200 and ov >= .3 * AREA[cid]):
            out.append({"k": kind, "n": name, "share": round(ov / AREA[cid], 3), "of": round(ov / ra, 3), "sr": sr})
    return sorted(out, key=lambda x: -x["share"])

# ---------- rivers, lakes, peaks ----------
riv = collections.defaultdict(list)
for f in json.load(open(NE + "ne_10m_rivers_lake_centerlines.geojson"))["features"]:
    p = f["properties"]
    if p.get("featurecla") == "River" and p.get("name") and (p.get("scalerank") or 99) <= 6:
        riv[p.get("name_en") or p["name"]].append((shape(f["geometry"]), p["scalerank"]))
RIV = [(n, unary_union([g for g, _ in v]), min(s for _, s in v)) for n, v in riv.items()]
def line_km(g):
    if g.is_empty: return 0
    gs = getattr(g, "geoms", [g]); t = 0
    for ln in gs:
        if hasattr(ln, "coords"): t += geod.line_length(*zip(*ln.coords)) / 1000
        else: t += line_km(ln)
    return t
def rivers(cid):
    g = SHP[cid]; out = []
    for n, rg, sr in RIV:
        if not rg.intersects(g.envelope) or not rg.intersects(g): continue
        km = line_km(rg.intersection(g))
        if km >= 150 or (km >= 40 and km >= .25 * math.sqrt(AREA[cid])): out.append({"n": n, "km": round(km), "sr": sr})
    return sorted(out, key=lambda x: (x["sr"], -x["km"]))[:5]
LK = []
for f in json.load(open(NE + "ne_10m_lakes.geojson"))["features"]:
    p = f["properties"]
    if p.get("name") and (p.get("scalerank") or 99) <= 5 and p.get("featurecla") in ("Lake", "Reservoir", "Alkaline Lake"):
        g = shape(f["geometry"]).buffer(0)
        LK.append((p.get("name_en") or p["name"], g, area_km2(g), p["featurecla"]))
def lakes(cid):
    g = SHP[cid]; out = []
    for n, lg, la, fc in LK:
        if lg.intersects(g):
            ov = area_km2(lg.intersection(g))
            if ov >= 300 or ov >= .5 * la and la >= 100: out.append({"n": n, "km2": round(ov), "res": fc == "Reservoir"})
    return sorted(out, key=lambda x: -x["km2"])[:4]
PK = []
for f in json.load(open(NE + "ne_10m_geography_regions_elevation_points.geojson"))["features"]:
    p = f["properties"]
    if p["featurecla"] in ("mountain",) and p.get("elevation") and p.get("name"):
        PK.append((p.get("name_en") or p["name"], float(p["elevation"]), Point(p["long_x"], p["lat_y"]), {p.get("nation1"), p.get("nation2")}))
ADMIN = {}
for f in adm["features"]:
    p = f["properties"]; code = next((p[k] for k in ("ISO_A2_EH", "ISO_A2", "WB_A2") if p.get(k) and p[k] != "-99"), None)
    if code in GEO_BY: ADMIN.setdefault(code, set()).update({p["ADMIN"], p["NAME"], p["SOVEREIGNT"]})
def peaks(cid):
    g = SHP[cid]; names = ADMIN.get(cid, set()) | {GEO_BY[cid]["n"], cid}
    near = g.buffer(0.05); edge = g.buffer(0.02)
    hits = sorted([(e, n) for n, e, pt, nat in PK if g.contains(pt) or (nat & names and near.contains(pt)) or (not any(nat) and edge.contains(pt))], reverse=True)
    return [{"n": n, "m": round(e)} for e, n in hits[:2]]

# ---------- seas ----------
MAR = []
for f in json.load(open(NE + "ne_50m_geography_marine_polys.geojson"))["features"]:
    p = f["properties"]
    if p["featurecla"] in ("sea", "gulf", "bay", "ocean", "strait", "channel", "sound"):
        MAR.append((p.get("name_en") or p["name"], p["featurecla"], shape(f["geometry"]).buffer(0)))
def seas(cid):
    if GEO_BY[cid]["ll"]: return []
    g = SIMP[cid].buffer(0.6); out = []
    for n, fc, mg in MAR:
        if mg.intersects(g): out.append({"n": n, "k": fc, "km": round(gdist(SIMP[cid], mg))})
    return sorted(out, key=lambda x: x["km"])

R = {}
for i, c in enumerate(GEO):
    cid = c["id"]
    R[cid] = {"cl": climate(cid), "lf": landforms(cid), "riv": rivers(cid), "lk": lakes(cid), "pk": peaks(cid), "sea": seas(cid), "km2": round(AREA[cid])}
    print(i, cid, file=sys.stderr)
json.dump(R, open("hs_raw.json", "w"), ensure_ascii=False)

# ---------- sea routes ----------
coastal = [c["id"] for c in GEO if not c["ll"]]
land_nb = {c["id"]: {NAME2ID[n] for n in c["b"] if n in NAME2ID} for c in GEO}
pairs = {}
for i, a in enumerate(coastal):
    for b in coastal[i + 1:]:
        A, B = SIMP[a], SIMP[b]
        ax0, ay0, ax1, ay1 = A.bounds; bx0, by0, bx1, by1 = B.bounds
        if bx0 > ax1 + 30 or ax0 > bx1 + 30 or by0 > ay1 + 30 or ay0 > by1 + 30: continue
        pairs[(a, b)] = gdist(A, B)
json.dump({f"{a}-{b}": round(d) for (a, b), d in pairs.items()}, open("hs_pairs.json", "w"))
print("pairs", len(pairs), file=sys.stderr)
