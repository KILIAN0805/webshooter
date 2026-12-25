"""MK4 exportieren: Viewer-Paket, Downloads, Druckdaten. Schrauben M3 werden gekauft (nur Anzeige)."""
import sys, os, json, base64, zipfile, shutil
sys.path.insert(0, '/home/claude')
import numpy as np, cadquery as cq, trimesh
import webshooter_mk4 as w, raster

REPO = "/home/claude/webshooter"
_E = __import__("os").environ
SLUG = "webshooter-mk4" + ((("-gummiband-1band" if w.N_BAND == 1 else "-gummiband-2baender")) if _E.get("WS_CLOSURE") == "gummi" else "") + ("-haube" if _E.get("WS_HAUBE") == "1" else "")
P = w.parts()
GUMMI = w.CLOSURE == "gummi"
HAUBE = w.HAUBE
NB = w.N_BAND
BAND_TXT = "1 Band" if NB == 1 else "2 Bänder"
NAME = "Webshooter MK4" + (f" Gummiband {BAND_TXT}" if GUMMI else "") + (" mit Haube" if HAUBE else "")
SC_A, SC_V = w.schraube(w.L_ACHSE), w.schraube(w.L_VORN)
INS_U, NUT = w.einsatz(w.INS_U_L), w.stoppmutter()


PRINT = [("01_Oberschale_Halterung", "Oberschale / Halterung", 1, P["1_Oberschale_Halterung"]),
         ("02_Schieber_mit_Armen", "Schieber mit Armen", 1, P["2_Schieber_mit_Armen"]),
         ("03_Abzug", "Abzug (Zunge)", 1, P["3_Abzug"])]
if HAUBE:
    PRINT.append(("05_Haube", "Haube", 1, P["5_Haube"]))
if not GUMMI:
    PRINT.append(("06_Unterschale", "Unterschale", 1, P["6_Unterschale"]))


# ---------- Druckrichtung ----------
import math
STAND = ("halter", "unter", "01", "06", "hebel", "10")     # x wird z
def rot_of(key):
    """3x3-Rotation aus CAD-Lage in Drucklage (z = oben auf dem Druckbett)."""
    if key in STAND:      # stehend auf der Rueckseite / Hebel flach auf der Seite
        return np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    if key in ("buegel", "11"):                     # flach auf der Rueckseite
        return np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    if key in ("schieber", "02"):                   # kopfueber
        return np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)
    return np.eye(3)


def rot_shape(key, sh):
    if key in STAND:
        return sh.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90)
    if key in ("buegel", "11"):
        return sh.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90)
    if key in ("schieber", "02"):
        return sh.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    return sh


def oriented(key, part):
    """CadQuery-Teil in Drucklage, auf z=0, in x/y zentriert."""
    Rm = rot_of(key)
    sh = part.val()
    sh = rot_shape(key, sh)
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
 "halter": {"txt": ["Obere Hälfte der Armschale mit Flaschenbett, senkrechtem Schlitz für die Platte des Sprühkopfs, Achse des Abzugs. Vorne geht das Bett weich in den breiteren Kopf über, die Schieberarme laufen knapp über dem Kopf.",
                    "Das Flaschenbett umfasst die Flasche etwas mehr als halb: Sie rastet ein. Hinten, wo die Druckscheibe läuft, greifen die Wände weit über die Scheibe (Öffnung oben nur 15 mm). Vorne ist das Bett offen, dort wird der Schieber eingelegt.",
                    "Unten links und rechts je ein Loch Ø 4,0 mm für einen Messing-Gewindeeinsatz M3 × 5,7. Darin dreht sich die Achse des Abzugs.",
                    (f"Statt Armschale: gewölbte Flügel auf dem Unterarm. Darunter {'ein geschlossener Tunnel' if NB == 1 else 'zwei geschlossene Tunnel'} (32 mm breit, 3,5 mm hoch) quer durch, für Stoffgummiband 30 mm. Unter dem Tunnel liegt ein 1,2 mm Boden auf der Haut." if GUMMI else "Die Armschale ist 5 mm schmaler als bei MK3, die Kanten am Arm sind innen abgerundet.")],
            "print": "PETG, 25 % Gyroid, 3 Wände, steht auf der flachen Rückseite, kein Rand, keine Stützen"},
 "unter": {"txt": [("Klappt auf der Kleinfingerseite am Scharnier auf. Auf der Daumenseite halten zwei Gummibänder über je zwei Knöpfen die Schale zu." if GUMMI else "Klappt auf der Kleinfingerseite am Scharnier auf, auf der Daumenseite rastet die Lippe ein."),
                   "Die Armschale ist 5 mm schmaler als bei MK3, die Kanten am Arm sind innen abgerundet. Endet 4 cm vor dem Handgelenk."], "print": "PETG, 20 %, 3 Wände, steht auf der flachen Rückseite, kein Rand, keine Stützen"},
 "abzug": {"txt": ["Finger drücken die Zunge Richtung Handfläche. Sie dreht sich um die vordere Achse und zieht dabei die Schieberarme nach vorne.",
                   "Wangen 4,2 mm dick. Unten dreht sie auf der Schraube M3 (Loch 3,3 mm, Schraube läuft frei). Oben je ein Loch Ø 4,0 mm für einen kurzen Messing-Gewindeeinsatz M3 × 4."],
           "print": "PETG, 60 % Gyroid, 5 Wände, flach auf der Unterseite, kein Rand, keine Stützen. Am stärksten belastet"},
 "schieber": {"name": "Schieber mit Armen", "txt": ["Druckplatte hinter dem Flaschenboden und zwei Arme bis vorne zum Abzug, alles ein Teil (früher Schieber + 2 Laschen).",
                    "Die Druckscheibe ist 9 mm lang und liegt direkt am Flaschenboden. Auch bei vollem Hub stecken noch 4,4 mm unter den Überhängen hinten. Der Steg über der Scheibe ist schmal (13 mm), damit er zwischen den Überhängen hinten durchpasst; die Querplatte zu den Armen liegt darüber. Vorne hat jeder Arm ein Langloch für die Schraube des Abzugs."],
              "print": "PETG, 50 %, 4 Wände, kopfüber, kein Rand, keine Stützen"},
 "haube": {"name": "Haube", "count": "1×", "txt": ["Deckel über Flasche und Mechanik, rastet auf zwei Pfostenpaaren ein. Innen kleine Vertiefungen für die Schraubenköpfe."],
           "print": "PETG, 15 %, 3 Wände, offen nach unten, Stützen nur unter dem Deckel"},
 "flasche": {"name": "Flasche (nachgemessen)", "txt": ["Glasflasche: Ø 25,5 mm, Deckel Ø 23,6 mm, darüber ein Ring Ø 18,1 mm. Glas 7 mm kürzer als bei MK3 angenommen.",
                    "Fährt beim Drücken 4 mm nach vorne. Nicht drucken."]},
 "kopf": {"name": "Sprühkopf (nachgemessen)", "txt": ["Ovale Platte 30 × 15 × 2 mm, Düse 23 mm lang (unten Ø 12,7, oben Ø 6,4 mm).",
                    "Steckt fest im Schlitz vorne und bewegt sich nicht."]},
 "sachse": {"name": "Schraube Achse M3×10", "count": "2×",
            "txt": ["Linsenkopfschraube M3 × 10 (ISO 7380), Innensechskant 2 mm. Geht durch das untere Loch der Wange (3,3 mm, läuft frei) in den Messing-Einsatz der Halterung und greift dort 5,4 mm.",
                    "Nicht ganz festziehen, sonst klemmt der Abzug: eindrehen bis Anschlag, dann eine Viertel- bis halbe Umdrehung zurück, bis der Abzug leicht dreht. Damit sie sich nicht losdreht, vorher einen Tropfen mittelfeste Schraubensicherung (z. B. Loctite 243) aufs Gewinde. Eine M3-Unterlegscheibe zwischen Kopf und Wange hilft."],
            "print": "Kaufteil"},
 "svorn": {"name": "Schraube oben M3×14", "count": "2×",
           "txt": ["Linsenkopfschraube M3 × 14 von außen durch das obere Wangenloch (3,3 mm) und das Langloch im Schieberarm. Innen am Arm kommt eine Stoppmutter M3 (DIN 985) drauf. Nicht festziehen: Der Arm muss im Langloch gleiten und der Abzug drehen können. Die Stoppmutter hält von selbst, auch wenn sie locker sitzt."],
           "print": "Kaufteil"},
 "eunten": {"name": "Gewindeeinsatz unten M3 × 5,7", "count": "2×",
            "txt": ["Messing-Gewindeeinsatz (Rändel, für Kunststoff) M3, 5,7 mm lang, außen ca. 4,6 mm. Loch in der Halterung 4,0 mm, 6,3 mm tief.",
                    "Mit dem Lötkolben (Spitze für Einsätze oder eine alte, ca. 220 °C für PETG) senkrecht von außen einschmelzen, bis er bündig ist. Nicht verkanten, kurz abkühlen lassen."],
            "print": "Kaufteil"},
 "mutter": {"name": "Stoppmutter M3", "count": "2×",
            "txt": ["DIN 985 mit Kunststoffring, 4 mm hoch. Sitzt innen am Schieberarm auf der oberen Schraube und läuft beim Drücken mit dem Arm mit."],
            "print": "Kaufteil"},
}
STEPS = [
 {"t": "Halterung bereitlegen", "parts": ["halter"], "x": "Du brauchst 2 Schrauben M3 × 10 und 2 × M3 × 14 (Linsenkopf, Inbus 2 mm), 2 Stoppmuttern M3, 2 Messing-Gewindeeinsätze M3 × 5,7, 2 Unterlegscheiben M3, mittelfeste Schraubensicherung, einen Lötkolben und einen 5,5er Gabelschlüssel oder eine Spitzzange" + (f", dazu Stoffgummiband 30 mm ({'ein Stück' if NB == 1 else 'zwei Stücke'})." if GUMMI else ".")},
 {"t": "Einsätze unten einschmelzen", "parts": ["eunten"], "x": "Halterung auf die Seite legen, Loch nach oben. Den langen Einsatz (5,7 mm) mit der kleinen Seite ins Loch stellen und mit dem Lötkolben (ca. 220 °C) gerade hineindrücken, bis er bündig mit der Außenfläche ist. Andere Seite genauso. Aufquellendes Plastik am Rand mit dem Cutter wegnehmen."}]
if not GUMMI:
    STEPS.append({"t": "Unterschale anbauen", "parts": ["unter", "pin"], "x": "Scharnierglieder ineinanderstecken und das Stück Filament (1,75 mm, ca. 11 cm) durchschieben. Beide Enden kurz anwärmen und platt drücken."})
STEPS += [
 {"t": "Schieber einsetzen", "parts": ["schieber"], "x": "Den Schieber vorne im offenen Teil des Betts einlegen, die Scheibe etwa 10 mm vor den Überhängen. Dann nach hinten schieben, bis die Scheibe an der Rückwand liegt: Sie steckt jetzt unter den Überhängen und kann nicht mehr nach oben raus. Ist später die Flasche drin, kann er auch nicht mehr nach vorne."},
 {"t": "Abzug ansetzen", "parts": ["sachse"], "x": "Wangen außen an die Halterung legen. Je eine Schraube M3 × 10 mit Unterlegscheibe und einem Tropfen Schraubensicherung durch das untere Wangenloch in den Einsatz drehen. Bis Anschlag, dann eine Viertel- bis halbe Umdrehung zurück, bis der Abzug leicht dreht. Sicherung 10 Minuten anziehen lassen, dabei nicht mehr verdrehen."},
 {"t": "Abzug mit den Armen verbinden", "parts": ["svorn", "mutter"], "x": "Das obere Wangenloch über das Langloch im Arm legen und je eine Schraube M3 × 14 von außen durchstecken. Innen am Arm die Stoppmutter mit Zange oder Gabelschlüssel festhalten und die Schraube eindrehen, bis alles anliegt, dann eine halbe Umdrehung zurück. Abzug bewegen: Er muss leicht laufen, der Arm darf nicht klemmen."},
 {"t": "Flasche einsetzen", "parts": ["flasche", "kopf"], "x": "Erst die Platte des Sprühkopfs senkrecht von oben in den Schlitz vorne stecken, dann die Flasche ins Bett drücken, bis sie einrastet. Der Boden liegt direkt an der Druckscheibe."}]
if HAUBE:
    STEPS.append({"t": "Haube aufsetzen", "parts": ["haube"], "x": "Gerade von oben aufdrücken, bis sie auf den Pfosten einrastet."})
STEPS.append({"t": "Am Arm befestigen", "parts": [], "x": ((("Das offene Stoffgummiband einmal durch den Tunnel unter der Halterung fädeln und zu einem Ring zusammennähen (Länge etwa Unterarmumfang minus 3 cm). Dann den Ring drehen, bis die Naht im Tunnel liegt. Hand durch den Ring stecken und den Webshooter auf den Unterarm schieben.") if NB == 1 else "Je ein offenes Stoffgummiband durch die beiden Tunnel unter der Halterung fädeln und zu Ringen zusammennähen (je etwa Umfang an der Stelle minus 3 cm, der hintere ist länger). Die Ringe drehen, bis die Nähte in den Tunneln liegen. Hand durch beide Ringe stecken und den Webshooter auf den Unterarm schieben.") if GUMMI else "Unterschale um den Arm klappen und auf der Daumenseite andrücken, bis die Lippe einrastet. Aufmachen: an der Griffmulde mit dem Fingernagel aufhebeln.")})
STEPS.append({"t": "Testen", "parts": [], "press": True, "x": "Zuerst mit Wasser testen. Abzug langsam drücken: Die Flasche fährt 4 mm nach vorne und sprüht. Nie auf Gesicht oder Augen richten."})


ANLEITUNG = """SLICER-EINSTELLUNGEN WEBSHOOTER MK4 - Bambu Lab H2D, Bambu Studio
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

REIHENFOLGE
---------------------------------------------------------------------
1. Alle Teile zusammen auf eine Platte.
   Auf der Website unter Drucken -> Druckplatte sieht man, wie sie liegen.
2. Kaufen: 2x M3 x 10 und 2x M3 x 14 Linsenkopf (ISO 7380), 2x Stoppmutter M3 (DIN 985), 2x Messing-Gewindeeinsatz M3 x 5,7 (Loch 4,0 mm),
   2x Unterlegscheibe M3, mittelfeste Schraubensicherung (z. B. Loctite 243).
   Löcher für die Einsätze sind fertig im Modell, nicht aufbohren.
3. Scharnierstift: 1,75-mm-Filament, ca. 11 cm.
"""
if GUMMI:
    _a = ANLEITUNG.index("06 Unterschale (1x)"); _b = ANLEITUNG.index("02 Schieber mit Armen")
    ANLEITUNG = ANLEITUNG[:_a] + ANLEITUNG[_b:]
    ANLEITUNG = ANLEITUNG.replace("3. Scharnierstift: 1,75-mm-Filament, ca. 11 cm.", "3. Stoffgummiband 30 mm breit, " + ("ein Ring" if NB == 1 else "zwei Ringe") + " zusammengenäht.")
if HAUBE:
    _r = ANLEITUNG.index("REIHENFOLGE")
    ANLEITUNG = ANLEITUNG[:_r] + """05 Haube (1x) - offen nach unten, flache Oberseite unten
  Schichthöhe ...... 0,20 mm
  Wandschleifen .... 3
  Fülldichte ....... 15 %, Gyroid
  Stützen EIN: Baum (Tree), nur Bauplatte (On build plate only), Winkel 40 Grad
  Stützen -> Filament für Schnittstelle ... PLA (dann fallen sie fast von selbst ab)
  Kein Rand


""" + ANLEITUNG[_r:]


KAUFEN = ["2× Unterlegscheibe M3 (unter die Köpfe der Achsschrauben)", "Schraubensicherung mittelfest, z. B. Loctite 243",
          "Werkzeug: Inbus 2 mm, Lötkolben (für die Messing-Einsätze), Spitzzange oder Gabelschlüssel 5,5 mm"]
if GUMMI:
    KAUFEN.append("Stoffgummiband 30 mm breit, " + ("1 Stück" if NB == 1 else "2 Stücke") + ", je etwa Unterarmumfang minus 3 cm plus 2 cm zum Nähen, dazu Nadel und Faden")


def pack(path):
    a, b = w.hinge_axis(); d = b - a
    pin = cq.Workplane(obj=cq.Solid.makeCylinder(0.87, d.Length + 6, a - d.normalized() * 3, d.normalized()))
    meshes = {"halter": P["1_Oberschale_Halterung"],

              "schieber": P["2_Schieber_mit_Armen"], "abzug": P["3_Abzug"].translate((-w.PIV_X, 0, -w.PIV_Z)),
              "fl_body": body_only(), "fl_head": head_only(), "screw8": SC_A, "screw5": SC_V, "ins_u": INS_U, "nut": NUT}
    if not GUMMI:
        meshes["unter"] = P["6_Unterschale"]; meshes["pin"] = pin
    if HAUBE:
        meshes["haube"] = P["5_Haube"]
    out = {"geo": {k: enc(v) for k, v in meshes.items()}, "variant": "schrauben", "teile": TEILE, "steps": STEPS, "kaufen": KAUFEN, "ar": f"ar/{SLUG}.usdz"}
    out["k"] = dict(PAD_X=w.PAD_X, PIV_X=w.PIV_X, PIV_Z=w.PIV_Z, LINK_Z=w.LINK_Z, ARM_S=w.ARM_S, X_PIN=w.X_BOT - w.PUSH_T / 2,
                    LK0=w.LK0, LK1=w.LK1, CH1=w.CH1, HWF=w.HWF, STROKE=w.STROKE, LEER=w.LEER, HW=w.HW, AZ=w.AZ,
                    hinge=[a.toTuple(), b.toTuple()], pin_len=round(d.Length + 6))
    dr = {}
    for k, p in {kk: meshes[kk] if kk != "abzug" else P["3_Abzug"] for kk in ("halter", "unter", "haube", "schieber", "abzug") if kk in meshes}.items():
        s = p.val(); dr[k] = {"v": round(s.Volume(), 1), "a": round(s.Area(), 1)}
    out["druck"] = dr
    # ---- virtuelles Druckbett (Bambu Lab H2D, sicher nutzbar 300 x 320 mm) ----
    BW, BD, GAP = 300.0, 320.0, 10.0
    inst = [e for e in [("halter", "halter", 1), ("unter", "unter", 1), ("abzug", "abzug", 1), ("schieber", "schieber", 1),
                        ("haube", "haube", 1)] if e[1] in meshes]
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
            sh = rot_shape(pid, sh)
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
    print("Druckbett:", len(placed), "Teile, belegt bis y =", round(y + rowd, 1), "mm")
    json.dump(out, open(path, "w"))
    print("Paket", round(os.path.getsize(path) / 1e6, 2), "MB")


def downloads():
    d = f"{REPO}/downloads/{SLUG}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    hw = ("Dazu kaufen: 2x Linsenkopfschraube M3 x 10, 2x M3 x 14, 2x Stoppmutter M3, 2x Messing-Gewindeeinsatz M3 x 5,7, 2 Unterlegscheiben M3, Schraubensicherung mittelfest. Material PETG (PLA geht auch). "
          "Infill: Abzug 60 % Gyroid mit 5 Wänden, Schieber 50 % mit 4 Wänden, Oberschale 25 % mit 3 Wänden, "
          + (("Am Arm hält ein Ring aus Stoffgummiband 30 mm, durch den Tunnel unter der Halterung, zusammengenäht." if NB == 1 else "Am Arm halten zwei Ringe aus Stoffgummiband 30 mm, durch die Tunnel unter der Halterung, zusammengenäht.") if GUMMI else "Unterschale 20 %. Scharnierstift: 1,75-mm-Filament, ca. 11 cm, Enden leicht platt drücken.") + (" Haube 15 %, Stützen nur unter dem Deckel." if HAUBE else ""))
    man = {"titel": NAME, "teile": [], "hinweis": hw}
    for key, name, count, p in PRINT:
        p = oriented(key[:2], p)                     # schon richtig gedreht fuers Druckbett
        stl = f"{d}/{key}.stl"; cq.exporters.export(p, stl, tolerance=0.05, angularTolerance=0.1)
        cq.exporters.export(p, f"{d}/{key}.step")
        m = trimesh.load(stl); m.export(f"{d}/{key}.obj"); m.export(f"{d}/{key}.3mf")
        files = {f: f"{key}.{f}" for f in ("stl", "step", "3mf", "obj")}
        man["teile"].append({"name": name, "anzahl": count, "dateien": files, "key": key,
                             "groesse": {f: os.path.getsize(f"{d}/{v}") for f, v in files.items()}})
    asm = cq.Assembly()
    for key, name, count, p in PRINT[:4]:
        asm.add(p, name=key)
    asm.add(w.flasche(), name="Flasche_nur_Ansicht")

    for i, s in enumerate((1, -1)):
        for st, x, y, z, n in ((SC_A, w.PIV_X, w.CH1, w.PIV_Z, "M3x10_Achse"), (SC_V, w.PIV_X, w.CH1, w.LINK_Z, "M3x14_oben"),
                               (INS_U, w.PIV_X, w.HWF, w.PIV_Z, "Einsatz_M3x5_7"), (NUT, w.PIV_X, w.LK0 - 0.1, w.LINK_Z, "Stoppmutter_M3")):
            t = st if s > 0 else st.rotate((0, 0, 0), (0, 0, 1), 180)
            asm.add(t.translate((x, s * y, z)), name=f"Schraube_{n}_{i + 1}")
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
    pack(f"{REPO}/modelle/{SLUG}.json")
    downloads()
    L = json.load(open(f"{REPO}/modelle/liste.json"))
    if not any(x["file"].endswith(SLUG + ".json") for x in L):
        L.append({"name": NAME, "file": f"modelle/{SLUG}.json"})
        json.dump(L, open(f"{REPO}/modelle/liste.json", "w"), ensure_ascii=False, indent=1)
    print("fertig")
