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
            "print": "PETG, 25 % Infill (Gyroid), 3 Wände, aufrecht. Plattenschlitz und Achslöcher ohne Support, nur unter der Armrundung Support"},
 "unter": {"txt": ["Klappt auf der Kleinfingerseite am Scharnier auf. Endet wie die Oberschale 4 cm vor dem Handgelenk, dadurch bleibt das Handgelenk frei."], "print": "PETG, 20 % Infill, 3 Wände, aufrecht, Support unter der Rundung"},
 "abzug": {"txt": ["Finger drücken die Zunge Richtung Handfläche. Sie dreht sich um die vordere Achse und zieht dabei die Schieberarme nach vorne.",
                   "Drehpunkt deutlich dicker als bei MK2 (Wangen 4,2 statt 2,5 mm). Die ganze Zunge liegt 5 mm weiter vom Arm weg."],
           "print": "PETG, 60 % Infill (Gyroid), 5 Wände, flach auf der Unterseite liegend, ohne Support. Das am stärksten belastete Teil"},
 "schieber": {"name": "Schieber mit Armen", "txt": ["Druckplatte hinter dem Flaschenboden und zwei Arme bis vorne zum Abzug, alles ein Teil (früher Schieber + 2 Laschen).",
                    "Vorne hat jeder Arm ein Langloch für den Stift des Abzugs. Die Flasche fährt 4 mm nach vorne, genau der Hub der Pumpe."],
              "print": "PETG, 50 % Infill, 4 Wände, kopfüber (flache Oberseite aufs Bett), ohne Support"},
 "haube": {"name": "Haube (optional)", "txt": ["Wird für die Funktion nicht gebraucht: Die Flasche rastet im Bett ein und die Platte steckt im Schlitz.",
                    "Wer sie druckt, steckt sie von oben auf. Sie verdeckt die Mechanik und hält die Flasche zusätzlich."], "print": "PETG, 15 % Infill, 2 Wände, auf der Seite liegend, mit Support"},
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


def pack(path):
    a, b = w.hinge_axis(); d = b - a
    pin = cq.Workplane(obj=cq.Solid.makeCylinder(0.87, d.Length + 6, a - d.normalized() * 3, d.normalized()))
    meshes = {"halter": P["1_Oberschale_Halterung"], "unter": P["6_Unterschale"], "haube": P["5_Haube"],
              "schieber": P["2_Schieber_mit_Armen"], "abzug": P["3_Abzug"].translate((-w.PIV_X, 0, -w.PIV_Z)),
              "fl_body": body_only(), "fl_head": head_only(), "pin": pin, "stift8": ST_A, "stift5": ST_V}
    out = {"geo": {k: enc(v) for k, v in meshes.items()}, "variant": "stifte", "teile": TEILE, "steps": STEPS, "abwahl": ["haube"]}
    out["k"] = dict(PIV_X=w.PIV_X, PIV_Z=w.PIV_Z, LINK_Z=w.LINK_Z, ARM_S=w.ARM_S, X_PIN=w.X_BOT - w.PUSH_T / 2,
                    LK0=w.LK0, LK1=w.LK1, CH1=w.CH1, STROKE=w.STROKE, LEER=w.LEER, HW=w.HW, AZ=w.AZ,
                    hinge=[a.toTuple(), b.toTuple()], pin_len=round(d.Length + 6))
    dr = {}
    for k, p in {"halter": P["1_Oberschale_Halterung"], "unter": P["6_Unterschale"], "haube": P["5_Haube"],
                 "schieber": P["2_Schieber_mit_Armen"], "abzug": P["3_Abzug"], "pachse": ST_A, "pvorn": ST_V}.items():
        s = p.val(); dr[k] = {"v": round(s.Volume(), 1), "a": round(s.Area(), 1)}
    out["druck"] = dr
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
        cq.exporters.export(p, f"{out}/{key}_{count}x.stl", tolerance=0.05, angularTolerance=0.1)
    print("fertig")
