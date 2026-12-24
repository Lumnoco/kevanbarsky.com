"""Draws the bike computer's map (KEV-553): the Fremont Bridge, Seattle, from US Census TIGER/Line 2025 (public domain).
Writes fremont.json, flat triangles per layer in screen pixels (246 wide, y down), which bike_computer.py reads,
and fremont-far.json, the same map wide enough for the screen to follow the whole ride (KEV-557).
The ride shown is made up: up Westlake, right over the bridge, right on N 34th St to Gas Works Park.
  uv run --with pyshp --with shapely --with networkx python blender/maps/fremont.py DIR
DIR holds, from www2.census.gov/geo/tiger/TIGER2025: ROADS/tl_2025_53033_roads.zip, AREAWATER/tl_2025_53033_areawater.zip, AREALM/tl_2025_53_arealm.zip"""
import sys, os, math, json, collections, shapefile, networkx as nx
from shapely.geometry import shape, box, LineString, Point
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles
D = sys.argv[1]; LON, LAT, M = -122.3424, 47.6474, 6.6                        # middle of the map; metres per screen pixel
X0, Y0, X1, Y1 = 0, 78, 246, 268                                              # the map's place on the 246 x 405 screen
KX, KY = 111320 * math.cos(math.radians(LAT)) / M, 111190 / M
px = lambda p: ((p[0] - LON) * KX + (X0 + X1) / 2, (Y0 + Y1) / 2 - (p[1] - LAT) * KY)
view = box(X0, Y0, X1, Y1); WIDE = box(-26, 5, 400, 270); far = WIDE.buffer(60)
def read(f):
    for s in shapefile.Reader(os.path.join(D, f)).iterShapeRecords(bbox=(LON - 0.04, LAT - 0.03, LON + 0.04, LAT + 0.03)):
        g = s.shape.__geo_interface__; yield g, s.record["FULLNAME"], s.record["MTFCC"]
def area(f, want): return unary_union([shape(dict(type=g["type"], coordinates=[[px(p) for p in r] for r in g["coordinates"]] if g["type"] == "Polygon" else [[[px(p) for p in r] for r in q] for q in g["coordinates"]])).buffer(0) for g, n, c in read(f) if want(n, c)])
water = area("tl_2025_53033_areawater.zip", lambda n, c: True); park = area("tl_2025_53_arealm.zip", lambda n, c: c == "K2180")
roads = collections.defaultdict(list); net = nx.Graph()
for g, n, c in read("tl_2025_53033_roads.zip"):
    for l in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]:
        l = [px(p) for p in l]
        if not LineString(l).intersects(far): continue
        big = c == "S1200" or n in ("Westlake Ave N", "Dexter Ave N", "Nickerson St", "Fremont Ave N", "N 34th St", "N 35th St", "N 36th St", "Stone Way N", "N Northlake Way", "4th Ave N", "Florentia St")
        roads["trail" if c == "S1820" else "big" if big else "small" if c == "S1400" else "skip"].append(LineString(l))
        if c == "S1400":
            q = [(round(x, 2), round(y, 2)) for x, y in l]
            for a, b in zip(q, q[1:]): net.add_edge(a, b, weight=math.dist(a, b) * (1 if big else 1.6), name=n)
near = lambda lon, lat, name: min((v for v in net if any(d["name"] == name for d in net[v].values())), key=lambda v: math.dist(v, px((lon, lat))))
def go(*stops): return [p for a, b in zip(stops, stops[1:]) for p in nx.shortest_path(net, a, b, "weight")]
A, B, C, E = near(-122.3405, 47.6405, "Westlake Ave N"), near(-122.34975, 47.6476, "Fremont Ave N"), near(-122.3478, 47.6493, "N 34th St"), near(-122.3345, 47.6467, "N Northlake Way")
path = go(A, B, C, E); route = LineString(path)
names = [net[a][b]["name"] for a, b in zip(path, path[1:]) if a != b]; print("route:", " > ".join(n for i, n in enumerate(names) if not i or n != names[i - 1]), f"{route.length * M:.0f} m")
turn = route.project(Point(min((p for p, q in zip(path, path[1:]) if p != q and net[p][q]["name"] == "Fremont Ave N"), key=lambda p: route.project(Point(p)))))
at = route.interpolate(turn - 350 / M); ahead = route.interpolate(turn - 300 / M); print("next leg:", round((route.project(Point(C)) - turn) * M), "m"); print("350 m before the turn onto the bridge:", at, "turn at", route.interpolate(turn))
line = lambda ls, w: unary_union([l.buffer(w / 2, quad_segs=2) for l in ls]) if ls else Point(-99, -99).buffer(1)
W = 246 / 48                                                                  # screen pixels in a millimetre
layers = dict(water=water.simplify(0.35), park=park.simplify(0.35), small=line(roads["small"], 0.42 * W), big=line(roads["big"], 0.85 * W), trail=line(roads["trail"], 0.35 * W), route=line([route.simplify(4)], 1.5 * W))
out = dict(rider=[at.x, at.y], heading=math.degrees(math.atan2(ahead.y - at.y, ahead.x - at.x)))
def flat(g, window):
    V, T = {}, []
    for t in constrained_delaunay_triangles(g.simplify(0.12).intersection(window)).geoms: T.append([V.setdefault((round(x, 2), round(y, 2)), len(V)) for x, y in list(t.exterior.coords)[:3]])
    return dict(v=list(V), t=[t for t in T if len(set(t)) == 3])
for k, g in layers.items(): out[k] = flat(g, view); print(k, len(out[k]["t"]), "triangles")
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fremont.json"), "w"), separators=(",", ":"))
ahead = [route.interpolate(d) for d in [route.project(at) + 4 * i for i in range(int((route.length - route.project(at)) / 4) + 1)]]
wide = dict(path=[(round(p.x, 2), round(p.y, 2)) for p in ahead], **{k: flat(layers[k], WIDE) for k in ("water", "park", "small", "big", "route")})
print("far:", {k: len(v["t"]) for k, v in wide.items() if k != "path"}, "path", len(ahead), ahead[-1])
json.dump(wide, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fremont-far.json"), "w"), separators=(",", ":"))
col = dict(water="#5387a8", park="#6f9460", small="#aaa899", big="#c2c1b8", trail="#4d7a45", route="#6f16c8")
svg = "".join(f'<path fill="{col[k]}" d="' + "".join("M" + "L".join(f"{out[k]['v'][i][0]},{out[k]['v'][i][1]}" for i in t) + "Z" for t in out[k]["t"]) + '"/>' for k in layers)
open(os.path.join(D, "preview.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 78 246 190" width="984" height="760"><rect y="78" width="246" height="190" fill="#8f8c7a"/>{svg}<circle cx="{at.x}" cy="{at.y}" r="5" fill="#fff"/></svg>')
