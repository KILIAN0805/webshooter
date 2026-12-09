"""MK3 exportieren: Viewer-Paket, Downloads (ohne Schrauben), Toleranz-Testteil, Druckdaten."""
import sys, os, json, base64, zipfile, shutil
sys.path.insert(0, '/home/claude')
import numpy as np, cadquery as cq, trimesh
import webshooter_mk3 as w, raster

REPO = "/home/claude/webshooter"
SLUG = "webshooter-mk3-ohne-schrauben"
P = w.parts()
ST_A, ST_V = w.stift(w.L_ACHSE), w.stift(w.L_VORN)


def testteil():
    """Toleranz-Test: 6 Querloecher (wie die Achse) + 3 Schlitze fuer die Platte. Fase = kleine Seite."""
    b = w.box(0, 64, 0, 12, 0, 10)
    for i, d in enumerate((3.0, 3.1, 3.25, 3.4, 3.5, 3.6)):
        b = b.cut(w.ycyl_td(d / 2, -1, 13, 6 + 10.4 * i, 4.5))
    b = b.union(w.box(64, 90, 0, 12, 0, 10))
    for i, t in enumerate((2.2, 2.4, 2.6)):
        x = 69 + 8 * i
        b = b.cut(w.box(x - t / 2, x + t / 2, -1, 13, 3, 11))
    return b.cut(w.box(-4, 4, -1, 13, 6, 14).rotate((0, 0, 10), (0, 1, 10), 45))   # Fase = Seite mit kleinen Loechern


TT = testteil()

PRINT = [("01_Oberschale_Halterung", "Oberschale / Halterung", 1, P["1_Oberschale_Halterung"]),
         ("02_Schieber_mit_Armen", "Schieber mit Armen", 1, P["2_Schieber_mit_Armen"]),
         ("03_Abzug", "Abzug (Zunge)", 1, P["3_Abzug"]),
         ("05_Haube", "Haube (optional)", 1, P["5_Haube"]),
         ("06_Unterschale", "Unterschale", 1, P["6_Unterschale"]),
         ("07_Steckstift_Achse", f"Steckstift Achse {w.L_ACHSE} mm", 2, ST_A),
         ("08_Steckstift_vorne", f"Steckstift vorne {w.L_VORN} mm", 2, ST_V),
         ("09_Toleranztest", "Toleranz-Testteil (zuerst drucken)", 1, TT)]


# ---------- Druckrichtung ----------
import math
def rot_of(key):
    """3x3-Rotation aus CAD-Lage in Drucklage (z = oben auf dem Druckbett)."""
    if key in ("halter", "unter", "01", "06"):      # stehend auf der Rueckseite
        return np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    if key in ("schieber", "02"):                   # kopfueber
        return np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)
    return np.eye(3)


def oriented(key, part):
    """CadQuery-Teil in Drucklage, auf z=0, in x/y zentriert."""
    Rm = rot_of(key)
    sh = part.val()
    if not np.allclose(Rm, np.eye(3)):
        if key in ("halter", "unter", "01", "06"):
            sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90)
        else:
            sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
    return cq.Workplane(obj=sh)


def supports_for(m):
    """Senkrechte Stuetzsaeulen (Baumstuetzen grob) fuer ein Mesh in Drucklage: [x, y, z_oben]."""
    fn = m.face_normals; c = m.triangles_center
    bad = (fn[:, 2] < -0.70) & (c[:, 2] > 0.6)
    if not bad.any():
        return []
    pts = c[bad]; cell = 5.0
    keys = {}
    for p in pts:
        k = (round(p[0] / cell), round(p[1] / cell))
        if k not in keys or p[2] < keys[k][2]:
            keys[k] = p
    out = []
    origins = np.array([[p[0], p[1], 0.05] for p in keys.values()])
    if not len(origins):
        return []
    locs, idx, _ = m.ray.intersects_location(origins, np.tile([0, 0, 1.0], (len(origins), 1)), multiple_hits=False)
    first = {i: l for l, i in zip(locs, idx)}
    for i, p in enumerate(keys.values()):
        if i in first and abs(first[i][2] - p[2]) < 0.8:
            out.append([round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 1)])
    return out


def body_only():
    return w.flasche_koerper()


def head_only():
    return w.flasche_kopf()


def enc(wp):
    m = raster.mesh_of(wp, 0.05, 0.12).smooth_shaded
    q = np.round(m.vertices / 0.005).astype(np.int16); n = np.round(m.vertex_normals * 127).astype(np.int8)
    return dict(p=base64.b64encode(q.tobytes()).decode(), n=base64.b64encode(n.tobytes()).decode(),
                i=base64.b64encode(m.faces.astype(np.uint32).tobytes()).decode())


TEILE = {
 "halter": {"txt": ["Obere Hälfte der Armschale mit Flaschenbett, senkrechtem Schlitz für die Platte des Sprühkopfs, Achse des Abzugs und zwei Kanälen für die Schieberarme.",
                    "Das Flaschenbett umfasst die Flasche etwas mehr als halb: Sie rastet ein und hält auch ohne Haube."],
            "print": "PETG, 25 % Gyroid, 3 Wände, steht auf der flachen Rückseite, kein Rand, keine Stützen"},
 "unter": {"txt": ["Klappt auf der Kleinfingerseite am Scharnier auf. Endet wie die Oberschale 4 cm vor dem Handgelenk, dadurch bleibt das Handgelenk frei."], "print": "PETG, 20 %, 3 Wände, steht auf der flachen Rückseite, kein Rand, keine Stützen"},
 "abzug": {"txt": ["Finger drücken die Zunge Richtung Handfläche. Sie dreht sich um die vordere Achse und zieht dabei die Schieberarme nach vorne.",
                   "Drehpunkt deutlich dicker als bei MK2 (Wangen 4,2 statt 2,5 mm). Die ganze Zunge liegt 5 mm weiter vom Arm weg."],
           "print": "PETG, 60 % Gyroid, 5 Wände, flach auf der Unterseite, kein Rand, keine Stützen. Am stärksten belastet"},
 "schieber": {"name": "Schieber mit Armen", "txt": ["Druckplatte hinter dem Flaschenboden und zwei Arme bis vorne zum Abzug, alles ein Teil (früher Schieber + 2 Laschen).",
                    "Vorne hat jeder Arm ein Langloch für den Stift des Abzugs. Die Flasche fährt 4 mm nach vorne, genau der Hub der Pumpe."],
              "print": "PETG, 50 %, 4 Wände, kopfüber, kein Rand, keine Stützen"},
 "haube": {"name": "Haube (optional)", "txt": ["Wird für die Funktion nicht gebraucht: Die Flasche rastet im Bett ein und die Platte steckt im Schlitz.",
                    "Wer sie druckt, steckt sie von oben auf. Sie verdeckt die Mechanik und hält die Flasche zusätzlich."], "print": "PETG, 15 %, 2 Wände, offen nach unten, Baumstützen nur auf der Platte (Schnittstelle PLA)"},
 "flasche": {"name": "Flasche (nachgemessen)", "txt": ["10-ml-Glasflasche: Ø 25,5 mm, Deckel Ø 23,6 mm, darüber ein Ring Ø 18,1 mm.",
                    "Fährt beim Drücken 4 mm nach vorne. Nicht drucken."]},
 "kopf": {"name": "Sprühkopf (nachgemessen)", "txt": ["Ovale Platte 30 × 15 × 2 mm, Düse 23 mm lang (unten Ø 12,7, oben Ø 6,4 mm).",
                    "Steckt fest im Schlitz vorne und bewegt sich nicht."]},
 "pachse": {"name": f"Steckstift Achse ({w.L_ACHSE} mm)", "count": "2×",
            "txt": [f"Gedruckter Stift, Schaft 3,0 mm, {w.L_ACHSE} mm lang, Kopf 6 mm.",
                    "Sitzt fest in der Halterung (Loch 3,25 mm) und dreht frei im Abzug (Loch 3,5 mm)."], "print": "PETG, 100 % Infill, liegend auf der flachen Seite"},
 "pvorn": {"name": f"Steckstift vorne ({w.L_VORN} mm)", "count": "2×",
           "txt": [f"Gedruckter Stift, 3,0 mm, {w.L_VORN} mm lang. Sitzt fest im oberen Loch der Wange und läuft im Langloch des Schieberarms."],
           "print": "PETG, 100 % Infill, liegend auf der flachen Seite"},
}
STEPS = [
 {"t": "Testteil prüfen", "parts": [], "x": "Zuerst das Toleranz-Testteil drucken und einen Steckstift probieren. Das Loch mit 3,25 mm (drittes von der Fase aus) muss stramm gehen, das mit 3,5 mm (fünftes) locker. Die Platte des Sprühkopfs muss in den Schlitz mit 2,4 mm (mittlerer) passen. Wenn nicht: Bescheid sagen, dann werden die Maße angepasst."},
 {"t": "Oberschale bereitlegen", "parts": ["halter"], "x": "Flaschenbett nach oben hinlegen."},
 {"t": "Unterschale anbauen", "parts": ["unter", "pin"], "x": "Scharnierglieder ineinanderstecken und das Stück Filament (1,75 mm, ca. 11 cm) durchschieben. Beide Enden kurz anwärmen und platt drücken."},
 {"t": "Schieber einsetzen", "parts": ["schieber"], "x": "Die Druckplatte hinten ins Flaschenbett legen, die beiden Arme vorne in die Kanäle links und rechts."},
 {"t": "Abzug ansetzen", "parts": ["abzug", "pachse"], "x": f"Die Wangen des Abzugs außen an die Halterung führen und je einen Steckstift ({w.L_ACHSE} mm) durch die Wange in die Halterung drücken."},
 {"t": "Abzug mit den Armen verbinden", "parts": ["pvorn"], "x": f"Das obere Loch der Wange über das Langloch im Arm legen und je einen Steckstift ({w.L_VORN} mm) durchstecken. Abzug bewegen: Er muss leicht laufen."},
 {"t": "Flasche einsetzen", "parts": ["flasche", "kopf"], "x": "Erst die Platte des Sprühkopfs senkrecht von oben in den Schlitz vorne stecken, dann die Flasche ins Bett drücken, bis sie einrastet."},
 {"t": "Haube aufsetzen (optional)", "parts": ["haube"], "x": "Nur wenn gedruckt: gerade von oben aufdrücken, bis sie einrastet."},
 {"t": "Testen", "parts": [], "press": True, "x": "Zuerst mit Wasser testen. Abzug langsam drücken: Die Flasche fährt 4 mm nach vorne und sprüht. Nie auf Gesicht oder Augen richten."}]


ANLEITUNG = """SLICER-EINSTELLUNGEN WEBSHOOTER MK3 - Bambu Lab H2D, Bambu Studio
=====================================================================

GRUNDEINSTELLUNG (oben links, gilt für alle Teile)
---------------------------------------------------------------------
Drucker:   Bambu Lab H2D, Düse 0,4 mm
Düse:      Alles mit EINER Düse drucken (die rechte), nur ein Filament.
           Weil alles schwarz ist, gibt es keinen Farbwechsel und kein Spül-Abfall.
Platte:    Textured PEI Plate
Filament:  PETG (Bambu PETG HF oder Generic PETG), Schwarz
           Temperaturen NICHT ändern, die kommen aus dem Filament-Profil.
Prozess:   "0.20mm Standard"

Dann im Prozess-Bereich (Ansicht "Erweitert" einschalten) GLOBAL ändern:
  Andere   (Others)   -> Rand-Typ (Brim type) ..................... Kein Rand (No brim)
  Stützen  (Support)  -> Stützen aktivieren (Enable support) ....... AUS
  Qualität (Quality)  -> Nahtposition (Seam position) .............. Hinten (Back)
  Qualität (Quality)  -> Elefantenfuß-Kompensation (Elephant foot) . 0,15 mm

Die Dateien sind schon richtig gedreht: NICHT drehen, NICHT "Auf Fläche legen".
Vor dem Druck die Platte mit Spülmittel und warmem Wasser waschen und gut trocknen.


PRO TEIL EINSTELLEN
---------------------------------------------------------------------
So geht's: Teil in der Objektliste links anklicken, dann oben im Prozess-Bereich
von "Global" auf "Objekt" umschalten (oder Rechtsklick auf das Teil ->
"Einstellungen hinzufügen"). Alles, was unten nicht steht, bleibt wie global.

01 Oberschale / Halterung (1x) - steht auf der flachen Rückseite
  Schichthöhe (Layer height) ............................ 0,20 mm
  Stärke -> Wandschleifen (Wall loops) .................. 3
  Stärke -> Obere Schalenschichten (Top shell layers) ... 5
  Stärke -> Untere Schalenschichten (Bottom shell layers) 4
  Stärke -> Fülldichte (Sparse infill density) .......... 25 %
  Stärke -> Füllmuster (Sparse infill pattern) .......... Gyroid
  Stützen ............................................... AUS
  Rand .................................................. Kein Rand

06 Unterschale (1x) - steht auf der flachen Rückseite
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 3
  Obere / Untere Schalenschichten ... 4 / 4
  Fülldichte ....... 20 %, Gyroid
  Stützen AUS, Kein Rand

02 Schieber mit Armen (1x) - kopfüber, flache Seite unten
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 4
  Obere / Untere Schalenschichten ... 5 / 5
  Fülldichte ....... 50 %, Gyroid
  Stützen AUS, Kein Rand

03 Abzug / Zunge (1x) - flach auf der Unterseite  (am stärksten belastet!)
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 5
  Obere / Untere Schalenschichten ... 6 / 6
  Fülldichte ....... 60 %, Gyroid
  Stützen AUS, Kein Rand

07 Steckstift Achse (2x) und 08 Steckstift vorne (2x) - liegend, flache Seite unten
  Schichthöhe ...... 0,12 mm   (feiner, damit die Stifte schön rund werden)
  Wandschleifen .... 4
  Fülldichte ....... 100 %, Muster: Gerade Linien (Rectilinear)
  Stützen AUS, Kein Rand
  Tipp: alle 4 Stifte auf einer Platte zusammen, nicht einzeln.

09 Toleranz-Testteil (1x) - flach  (ZUERST drucken!)
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 3
  Fülldichte ....... 20 %, Gyroid
  Stützen AUS, Kein Rand
  Gleich wie die echten Teile drucken, sonst stimmt der Test nicht.

05 Haube (optional, 1x) - offen nach unten
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 2
  Obere / Untere Schalenschichten ... 4 / 3
  Fülldichte ....... 15 %, Gyroid
  Stützen -> Stützen aktivieren .................. AN
  Stützen -> Typ (Type) .......................... Baum (automatisch) / Tree (auto)
  Stützen -> Nur auf der Druckplatte (On build plate only) ... AN
  Stützen -> Filament für Schnittstelle (Support interface filament) ... PLA
             (PLA in die LINKE Düse legen. Der H2D wechselt dann einfach die Düse,
              das macht kaum Abfall. PLA klebt nicht an PETG, die Stützen fallen
              fast von selbst ab.)
  Ohne PLA stattdessen: Stützen -> Oberer Z-Abstand (Top Z distance) ... 0,24 mm


REIHENFOLGE
---------------------------------------------------------------------
1. Testteil + 1 Steckstift drucken und probieren (Website, Reiter Aufbau, Schritt 1).
2. Wenn alles passt: alle anderen Teile zusammen auf eine Platte.
   Auf der Website unter Drucken -> Druckplatte sieht man, wie sie liegen.
"""


def pack(path):
    a, b = w.hinge_axis(); d = b - a
    pin = cq.Workplane(obj=cq.Solid.makeCylinder(0.87, d.Length + 6, a - d.normalized() * 3, d.normalized()))
    meshes = {"halter": P["1_Oberschale_Halterung"], "unter": P["6_Unterschale"], "haube": P["5_Haube"],
              "schieber": P["2_Schieber_mit_Armen"], "abzug": P["3_Abzug"].translate((-w.PIV_X, 0, -w.PIV_Z)),
              "fl_body": body_only(), "fl_head": head_only(), "pin": pin, "stift8": ST_A, "stift5": ST_V}
    out = {"geo": {k: enc(v) for k, v in meshes.items()}, "variant": "stifte", "teile": TEILE, "steps": STEPS, "abwahl": ["haube"], "ar": f"ar/{SLUG}.usdz"}
    out["k"] = dict(PAD_X=w.PAD_X, PIV_X=w.PIV_X, PIV_Z=w.PIV_Z, LINK_Z=w.LINK_Z, ARM_S=w.ARM_S, X_PIN=w.X_BOT - w.PUSH_T / 2,
                    LK0=w.LK0, LK1=w.LK1, CH1=w.CH1, STROKE=w.STROKE, LEER=w.LEER, HW=w.HW, AZ=w.AZ,
                    hinge=[a.toTuple(), b.toTuple()], pin_len=round(d.Length + 6))
    dr = {}
    for k, p in {"halter": P["1_Oberschale_Halterung"], "unter": P["6_Unterschale"], "haube": P["5_Haube"],
                 "schieber": P["2_Schieber_mit_Armen"], "abzug": P["3_Abzug"], "pachse": ST_A, "pvorn": ST_V}.items():
        s = p.val(); dr[k] = {"v": round(s.Volume(), 1), "a": round(s.Area(), 1)}
    out["druck"] = dr
    # ---- virtuelles Druckbett (Bambu Lab H2D, sicher nutzbar 300 x 320 mm) ----
    BW, BD, GAP = 300.0, 320.0, 10.0
    inst = [("halter", "halter", 1), ("unter", "unter", 1), ("abzug", "abzug", 1), ("schieber", "schieber", 1),
            ("pachse", "stift8", 2), ("pvorn", "stift5", 2), ("haube", "haube", 1)]
    placed = []
    x, y, rowd = GAP, GAP, 0.0
    for pid, gk, cnt in inst:
        part = meshes[gk]
        o = oriented(pid, part)
        bb = o.val().BoundingBox(); fw, fd = bb.xlen, bb.ylen
        for c in range(cnt):
            if x + fw > BW - GAP:
                x, y, rowd = GAP, y + rowd + GAP, 0.0
            px, py = x + fw / 2, y + fd / 2
            # Matrix Paket-Geometrie -> Bett: erst rotieren, dann verschieben
            Rm = rot_of(pid)
            sh = part.val()
            if not np.allclose(Rm, np.eye(3)):
                sh = sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90) if pid in ("halter", "unter") else \
                     sh.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
            b2 = sh.BoundingBox()
            t = np.array([px - (b2.xmin + b2.xmax) / 2, py - (b2.ymin + b2.ymax) / 2, -b2.zmin])
            M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = t
            e = {"id": pid, "geo": gk, "m": [round(float(v), 4) for v in M.flatten()]}
            if pid == "haube":
                mm = raster.mesh_of(cq.Workplane(obj=sh.translate(cq.Vector(*t))), 0.1, 0.3)
                e["stuetzen"] = supports_for(mm)
            placed.append(e)
            x += fw + GAP; rowd = max(rowd, fd)
    out["bett"] = {"w": BW, "d": BD, "name": "Bambu Lab H2D", "teile": placed}
    print("Druckbett:", len(placed), "Teile, belegt bis y =", round(y + rowd, 1), "mm; Stuetzen Haube:",
          len(next(p for p in placed if p["id"] == "haube").get("stuetzen", [])))
    json.dump(out, open(path, "w"))
    print("Paket", round(os.path.getsize(path) / 1e6, 2), "MB")


def downloads():
    d = f"{REPO}/downloads/{SLUG}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    hw = ("Keine Schrauben nötig. Zuerst das Toleranz-Testteil drucken und prüfen. Material PETG (PLA geht auch). "
          "Infill: Abzug 60 % Gyroid mit 5 Wänden, Schieber 50 % mit 4 Wänden, Steckstifte 100 % (liegend auf der flachen Seite), "
          "Oberschale 25 % mit 3 Wänden, Unterschale 20 %, Haube 15 % (optional), Testteil 20 %. "
          "Scharnierstift: 1,75-mm-Filament, ca. 11 cm, Enden leicht platt drücken.")
    man = {"titel": "Webshooter MK3 ohne Schrauben", "teile": [], "hinweis": hw}
    for key, name, count, p in PRINT:
        p = oriented(key[:2], p)                     # schon richtig gedreht fuers Druckbett
        stl = f"{d}/{key}.stl"; cq.exporters.export(p, stl, tolerance=0.05, angularTolerance=0.1)
        cq.exporters.export(p, f"{d}/{key}.step")
        m = trimesh.load(stl); m.export(f"{d}/{key}.obj"); m.export(f"{d}/{key}.3mf")
        files = {f: f"{key}.{f}" for f in ("stl", "step", "3mf", "obj")}
        man["teile"].append({"name": name, "anzahl": count, "dateien": files, "key": key,
                             "groesse": {f: os.path.getsize(f"{d}/{v}") for f, v in files.items()}})
    asm = cq.Assembly()
    for key, name, count, p in PRINT[:5]:
        asm.add(p, name=key)
    asm.add(w.flasche(), name="Flasche_nur_Ansicht")
    for i, s in enumerate((1, -1)):
        for st, x, y, z, n in ((ST_A, w.PIV_X, w.CH1, w.PIV_Z, "Achse"), (ST_V, w.PIV_X, w.CH1, w.LINK_Z, "vorne")):
            t = st if s > 0 else st.rotate((0, 0, 0), (0, 0, 1), 180)
            asm.add(t.translate((x, s * y, z)), name=f"Steckstift_{n}_{i + 1}")
    asm.save(f"{d}/00_Zusammenbau.step")
    man["zusammenbau"] = "00_Zusammenbau.step"; man["zusammenbau_groesse"] = os.path.getsize(f"{d}/00_Zusammenbau.step")
    z = f"{d}/{SLUG}_alle_Dateien.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(f"{d}/00_Zusammenbau.step", "00_Zusammenbau.step")
        for t in man["teile"]:
            for f, v in t["dateien"].items():
                zf.write(f"{d}/{v}", v)
        zf.writestr("LIESMICH.txt", man["titel"] + "\n\n" + "\n".join(f"{t['anzahl']}x {t['name']}" for t in man["teile"]) + "\n\n" + hw + "\n")
        zf.writestr("Druckanleitung_Bambu_H2D.txt", ANLEITUNG)
    open(f"{d}/Druckanleitung_Bambu_H2D.txt", "w").write(ANLEITUNG)
    man["anleitung"] = "Druckanleitung_Bambu_H2D.txt"
    man["zip"] = os.path.basename(z); man["zip_groesse"] = os.path.getsize(z)
    json.dump(man, open(f"{d}/dateien.json", "w"), ensure_ascii=False, indent=1)
    print("Downloads", len(os.listdir(d)), "Dateien, zip", round(os.path.getsize(z) / 1e6, 1), "MB")


if __name__ == "__main__":
    for n, p in [("testteil", TT), ("stift_a", ST_A), ("stift_v", ST_V)]:
        v = p.val(); print(n, v.isValid(), len(p.solids().vals()))
    pack(f"{REPO}/modelle/{SLUG}.json")
    downloads()
    L = json.load(open(f"{REPO}/modelle/liste.json"))
    if not any(x["file"].endswith(SLUG + ".json") for x in L):
        L.append({"name": "Webshooter MK3 ohne Schrauben", "file": f"modelle/{SLUG}.json"})
        json.dump(L, open(f"{REPO}/modelle/liste.json", "w"), ensure_ascii=False, indent=1)
    out = "/home/claude/outmk3"; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    for key, name, count, p in PRINT:
        if key.startswith("05"):
            continue
        cq.exporters.export(oriented(key[:2], p), f"{out}/{key}_{count}x.stl", tolerance=0.05, angularTolerance=0.1)
    print("fertig")
