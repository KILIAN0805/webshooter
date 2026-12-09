"""Toleranz-Testteil als auswählbares Teil ins MK3-Paket: Form, Druckdaten, Platz auf der Druckplatte."""
import json, base64, numpy as np, trimesh, sys
REPO = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/webshooter"
pkg = f"{REPO}/modelle/webshooter-mk3-ohne-schrauben.json"
D = json.load(open(pkg))
m = trimesh.load(f"{REPO}/downloads/webshooter-mk3-ohne-schrauben/09_Toleranztest.stl")
m.merge_vertices()
m.apply_translation(-m.bounds[0])          # liegt flach, Ecke bei 0
def enc(m):
    q = np.round(m.vertices / 0.005).astype(np.int16); n = np.round(m.vertex_normals * 127).astype(np.int8)
    return dict(p=base64.b64encode(q.tobytes()).decode(), n=base64.b64encode(n.tobytes()).decode(),
                i=base64.b64encode(m.faces.astype(np.uint32).tobytes()).decode())
def dec(g):
    q = np.frombuffer(base64.b64decode(g["p"]), np.int16).reshape(-1, 3) * 0.005
    return q
D["geo"]["ttest"] = enc(m)
D["druck"]["ttest"] = {"v": round(float(m.volume), 1), "a": round(float(m.area), 1)}
B = D["bett"]; boxes = []
for t in B["teile"]:
    if t["id"] == "ttest": continue
    P = dec(D["geo"][t["geo"]]); M = np.array(t["m"]).reshape(4, 4)
    W = P @ M[:3, :3].T + M[:3, 3]; boxes.append((*W[:, :2].min(0), *W[:, :2].max(0)))
sx, sy = m.extents[0], m.extents[1]; G = 8
spot = None
for y in np.arange(5, B["d"] - sy - 5, 2):
    for x in np.arange(5, B["w"] - sx - 5, 2):
        if all(x + sx + G < b[0] or x > b[2] + G or y + sy + G < b[1] or y > b[3] + G for b in boxes):
            spot = (x, y); break
    if spot: break
assert spot, "kein Platz"
B["teile"] = [t for t in B["teile"] if t["id"] != "ttest"] + [{"id": "ttest", "geo": "ttest", "m": [1, 0, 0, float(spot[0]), 0, 1, 0, float(spot[1]), 0, 0, 1, 0, 0, 0, 0, 1]}]
json.dump(D, open(pkg, "w"))
print("Testteil", [round(v, 1) for v in m.extents], "mm, Platz", spot, "Volumen", D["druck"]["ttest"])
