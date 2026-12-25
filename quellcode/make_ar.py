"""AR-Dateien (USDZ, Apple Quick Look) aus den Website-Paketen.
Echte Groesse (Meter), Y nach oben, unterste Stelle auf dem Tisch.
Animation in Endlosschleife: Abzug druecken -> Flasche faehrt vor -> loslassen."""
import json, base64, math, os, sys
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf, Vt, UsdUtils

REPO = "/home/claude/webshooter"
FPS, T_END = 24, 96


def dec(g):
    P = np.frombuffer(base64.b64decode(g["p"]), np.int16).reshape(-1, 3).astype(float) * 0.005
    N = np.frombuffer(base64.b64decode(g["n"]), np.int8).reshape(-1, 3).astype(float) / 127.0
    I = np.frombuffer(base64.b64decode(g["i"]), np.uint32).reshape(-1, 3)
    return P, N, I


def press(t):
    """0..1 Druckanteil ueber die Zeit (Frames)."""
    e = lambda u: 1 - (1 - u) ** 3
    if t < 18: return 0.0
    if t < 36: return e((t - 18) / 18)
    if t < 54: return 1.0
    if t < 78: return 1 - e((t - 54) / 24)
    return 0.0


def material(stage, path, rgb, rough=0.5, opacity=1.0, metal=0.0):
    m = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/PBR")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    if opacity < 1:
        sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(opacity)
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return m


def add_mesh(stage, path, geo, mat, xf=None):
    P, N, I = geo
    if xf is not None:
        R, t = xf
        P = P @ R.T + t; N = N @ R.T
    m = UsdGeom.Mesh.Define(stage, path)
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
    m.CreateFaceVertexCountsAttr(Vt.IntArray([3] * len(I)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(I.astype(np.int32).flatten()))
    m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(N.astype(np.float32)))
    m.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    m.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    m.CreateDoubleSidedAttr(False)
    UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat)
    return m


RZ180 = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1.0]])


def build(pkg_path, out_usdz, mit_haube=True):
    D = json.load(open(pkg_path)); G = D["geo"]; k = D["k"]
    geo = {n: dec(g) for n, g in G.items()}
    tmp = out_usdz.replace(".usdz", ".usdc")
    st = Usd.Stage.CreateNew(tmp)
    UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.y); UsdGeom.SetStageMetersPerUnit(st, 1.0)
    st.SetStartTimeCode(0); st.SetEndTimeCode(T_END); st.SetTimeCodesPerSecond(FPS); st.SetFramesPerSecond(FPS)
    root = UsdGeom.Xform.Define(st, "/Webshooter"); st.SetDefaultPrim(root.GetPrim())
    # CAD (mm, Z oben) -> Welt (m, Y oben), unterste Stelle auf y = 0, mittig
    statics = ["halter", "unter", "schieber", "fl_body", "fl_head"]
    allP = np.vstack([geo[n][0] for n in statics if n in geo])
    lo, hi = allP.min(0), allP.max(0); c = (lo + hi) / 2
    body = UsdGeom.Xform.Define(st, "/Webshooter/CAD")
    M = Gf.Matrix4d(1.0)
    # Spalten: x->x, z->y, y->-z ; Skalierung 0.001 ; Verschiebung
    rot = Gf.Matrix4d(1, 0, 0, 0,   0, 0, -1, 0,   0, 1, 0, 0,   0, 0, 0, 1)
    sc = Gf.Matrix4d(1.0).SetScale(0.001)
    tr = Gf.Matrix4d(1.0).SetTranslate(Gf.Vec3d(-c[0], -c[1], -lo[2]))
    body.AddTransformOp().Set(tr * sc * rot)
    L = "/Webshooter/Looks"
    black = material(st, L + "/Schwarz", (0.035, 0.037, 0.042), 0.55)
    glass = material(st, L + "/Glas", (0.08, 0.2, 0.7), 0.12, 0.55)
    white = material(st, L + "/Weiss", (0.92, 0.92, 0.9), 0.4)
    grey = material(st, L + "/Grau", (0.55, 0.56, 0.58), 0.5)
    brass = material(st, L + "/Messing", (0.79, 0.63, 0.24), 0.3, metal=0.9)
    base = "/Webshooter/CAD"
    add_mesh(st, base + "/Oberschale", geo["halter"], black)
    if "unter" in geo: add_mesh(st, base + "/Unterschale", geo["unter"], black)
    for gk, nm in (("hebel", "Verschluss_Hebel"), ("buegel", "Verschluss_Buegel")):
        if gk in geo: add_mesh(st, f"{base}/{nm}", geo[gk], black)
    if mit_haube and "haube" in geo: add_mesh(st, base + "/Haube", geo["haube"], black)
    if "pin" in geo: add_mesh(st, base + "/Scharnierstift", geo["pin"], grey)
    add_mesh(st, base + "/Spruehkopf", geo["fl_head"], white)
    amax = math.asin(k["STROKE"] / k["ARM_S"])
    frames = range(0, T_END + 1, 2)
    # Schieber + Flasche fahren vor
    for name, g, mat in (("Schieber", "schieber", black), ("Flasche", "fl_body", glass)):
        x = UsdGeom.Xform.Define(st, f"{base}/{name}_bewegt")
        op = x.AddTranslateOp()
        for f in frames:
            dx = k["ARM_S"] * math.sin(press(f) * amax)
            op.Set(Gf.Vec3d(dx, 0, 0), f)
        add_mesh(st, f"{base}/{name}_bewegt/{name}", geo[g], mat)
    # Abzug dreht um die Achse
    ax = UsdGeom.Xform.Define(st, base + "/Abzug_dreht")
    ax.AddTranslateOp().Set(Gf.Vec3d(k["PIV_X"], 0, k["PIV_Z"]))
    rop = ax.AddRotateYOp()
    for f in frames:
        rop.Set(math.degrees(press(f) * amax), f)
    add_mesh(st, base + "/Abzug_dreht/Abzug", geo["abzug"], black)
    st8 = geo.get("stift8") or geo.get("screw8"); st5 = geo.get("stift5") or geo.get("screw5")
    pmat = grey if "screw8" in geo else black
    for i, s in enumerate((1, -1)):
        R = np.eye(3) if s > 0 else RZ180
        if st5 is not None:
            add_mesh(st, f"{base}/Abzug_dreht/Stift_vorne_{i}", st5, pmat,
                     (R, np.array([0, s * k["CH1"], k["LINK_Z"] - k["PIV_Z"]])))
        if st8 is not None:
            add_mesh(st, f"{base}/Stift_Achse_{i}", st8, pmat, (R, np.array([k["PIV_X"], s * k["CH1"], k["PIV_Z"]])))
        if "ins_u" in geo:
            add_mesh(st, f"{base}/Einsatz_unten_{i}", geo["ins_u"], brass, (R, np.array([k["PIV_X"], s * k["HWF"], k["PIV_Z"]])))
        if "nut" in geo:
            add_mesh(st, f"{base}/Abzug_dreht/Stoppmutter_{i}", geo["nut"], grey, (R, np.array([0, s * (k["LK0"] - 0.1), k["LINK_Z"] - k["PIV_Z"]])))
        if "ins_o" in geo:
            add_mesh(st, f"{base}/Abzug_dreht/Einsatz_oben_{i}", geo["ins_o"], brass, (R, np.array([0, s * k["CH1"], k["LINK_Z"] - k["PIV_Z"]])))
    # alte Versionen: Laschen
    if "lasche" in geo:
        for i, s in enumerate((1, -1)):
            x = UsdGeom.Xform.Define(st, f"{base}/Lasche_{i}")
            to = x.AddTranslateOp(); ro = x.AddRotateYOp()
            for f in frames:
                a = press(f) * amax; dx = k["ARM_S"] * math.sin(a)
                xf = k["PIV_X"] + k["ARM_S"] * math.sin(a); zf = k["PIV_Z"] + k["ARM_S"] * math.cos(a); xr = k["X_PIN"] + dx
                tilt = math.atan2(zf - k["LINK_Z"], xf - xr)
                to.Set(Gf.Vec3d(xr, k["LK0"] if s > 0 else -k["LK1"], k["LINK_Z"]), f); ro.Set(-math.degrees(tilt), f)
            add_mesh(st, f"{base}/Lasche_{i}/Lasche", geo["lasche"], black)
    st.GetRootLayer().Save()
    if os.path.exists(out_usdz): os.remove(out_usdz)
    ok = UsdUtils.CreateNewARKitUsdzPackage(tmp, out_usdz)
    os.remove(tmp)
    size = hi - lo
    print(os.path.basename(out_usdz), "ok" if ok else "FEHLER", round(os.path.getsize(out_usdz) / 1e6, 1), "MB, Größe (mm):",
          [round(v) for v in size])
    return ok


if __name__ == "__main__":
    os.makedirs(f"{REPO}/ar", exist_ok=True)
    L = json.load(open(f"{REPO}/modelle/liste.json"))
    only = sys.argv[1:]
    for m in L:
        if only and not any(o in m["file"] for o in only):
            continue
        slug = os.path.basename(m["file"]).replace(".json", "")
        pkg = f"{REPO}/{m['file']}"
        out = f"{REPO}/ar/{slug}.usdz"
        ok1 = build(pkg, out, True)
        ok2 = build(pkg, out.replace(".usdz", "-ohne-haube.usdz"), False)
        if ok1 and ok2:
            D = json.load(open(pkg)); D["ar"] = f"ar/{slug}.usdz"; json.dump(D, open(pkg, "w"))
