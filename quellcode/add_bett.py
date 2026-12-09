"""Druckbett (Bambu Lab H2D) fuer Pakete ohne Bett nachruesten: Teile in CAD-Lage, Stuetzen per Strahltest."""
import json, base64, sys, numpy as np, trimesh
GEO = {"halter": "halter", "unter": "unter", "haube": "haube", "schieber": "schieber", "abzug": "abzug",
       "lasche": "lasche", "pachse": "stift8", "phint": "stift8", "pvorn": "stift5"}
CNT = {"lasche": 2, "pachse": 2, "phint": 2, "pvorn": 2}
ORDER = ["halter", "unter", "haube", "abzug", "schieber", "lasche", "pachse", "phint", "pvorn"]
def mesh(g):
    P = np.frombuffer(base64.b64decode(g["p"]), np.int16).reshape(-1, 3) * 0.005
    I = np.frombuffer(base64.b64decode(g["i"]), np.uint32).reshape(-1, 3)
    return trimesh.Trimesh(P, I, process=False)
def supports(m):
    fn = m.face_normals; c = m.triangles_center
    bad = (fn[:, 2] < -0.70) & (c[:, 2] > 0.6)
    if not bad.any(): return []
    keys = {}
    for p in c[bad]:
        k = (round(p[0] / 5), round(p[1] / 5))
        if k not in keys or p[2] < keys[k][2]: keys[k] = p
    vals = list(keys.values()); org = np.array([[p[0], p[1], 0.05] for p in vals])
    locs, idx, _ = m.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    first = {i: l for l, i in zip(locs, idx)}
    return [[round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 1)] for i, p in enumerate(vals)
            if i in first and abs(first[i][2] - p[2]) < 0.8]
for path in sys.argv[1:]:
    D = json.load(open(path))
    if D.get("bett") and not "--neu" in sys.argv: print(path, "hat schon ein Bett"); continue
    BW, BD, GAP = 300.0, 320.0, 10.0
    ids = [i for i in ORDER if i in (D.get("druck") or {}) and GEO[i] in D["geo"]]
    x, y, rowd, out = GAP, GAP, 0.0, []
    for pid in ids:
        m0 = mesh(D["geo"][GEO[pid]]); b = m0.bounds; fw, fd = b[1, 0] - b[0, 0], b[1, 1] - b[0, 1]
        for _ in range(CNT.get(pid, 1)):
            if x + fw > BW - GAP: x, y, rowd = GAP, y + rowd + GAP, 0.0
            t = np.array([x + fw / 2 - (b[0, 0] + b[1, 0]) / 2, y + fd / 2 - (b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
            M = np.eye(4); M[:3, 3] = t
            e = {"id": pid, "geo": GEO[pid], "m": [round(float(v), 4) for v in M.flatten()]}
            mm = m0.copy(); mm.apply_translation(t); s = supports(mm)
            if s: e["stuetzen"] = s
            out.append(e); x += fw + GAP; rowd = max(rowd, fd)
    D["bett"] = {"w": BW, "d": BD, "name": "Bambu Lab H2D", "teile": out}
    json.dump(D, open(path, "w"))
    print(path, len(out), "Teile, bis y", round(y + rowd), "Stuetzen:", {e["id"]: len(e.get("stuetzen", [])) for e in out if e.get("stuetzen")})
