"""Webshooter MK4 - wie MK3, aber (Kilian, 16.12.):
- echte Schrauben M3 statt gedruckter Steckstifte, runde Loecher (keine Tropfenform)
- Armschale 5 mm schmaler (2,5 mm je Seite)
- ohne Haube; 2 Kniehebel-Verschluesse auf der Daumenseite; Plattenschlitz 0,2 mm enger
- Flasche in echt 7 mm kuerzer als modelliert: Druckscheibe 7 mm dicker nach vorne, keine Luecke mehr
Masse in mm. X = entlang Arm (+X zur Hand, X=0 Handgelenksfalte), Y quer (+Y Daumenseite), Z weg von der Haut.
"""
import math
import cadquery as cq

# ---------------- Flasche (gemessen) ----------------
D_BOTTLE = 80 / math.pi     # Glas U 8,0 cm
D_CAP = 74 / math.pi        # Deckel U 7,4 cm
D_RING = 57 / math.pi       # glatter Ring U 5,7 cm
D_HUB = 47 / math.pi        # Hubzone U 4,7 cm
L_BODY, L_CAP, L_RING = 39.0, 21.0, 14.0   # Glas: 7 mm kuerzer als bei MK3 angenommen (Luecke am Schieber)
STROKE = 4.0                # Hub (gemessen 0,4 cm)
GAP = L_RING + STROKE       # Deckel -> Platte
T_FL, FL_W, FL_H = 2.0, 30.0, 15.0      # Platte oval 30 x 15 x 2
D_NOZZLE = 40 / math.pi     # Duese unten U 4,0 cm (+ Ring fuer Schutzkappe)
D_TIP = 20 / math.pi        # Duese oben U 2,0 cm
L_NOZ = 23.0
PUSH_MAX = STROKE + 0.3     # Mechanik schafft etwas mehr als den Hub
# ---------------- Arm (16 / 21 cm) ----------------
WRIST_C, FORE_C, FORE_D = 168.0, 218.0, 120.0
R_ARM = 50.0
S_X0, S_X1 = -99.0, -40.0      # Armroehre buendig mit dem Gehaeuse hinten (stehend druckbar)
S_CL, S_T = 1.5, 2.8
NARROW = 2.5               # Schale je Seite 2,5 mm schmaler (MK4)
U_X1 = -40.0               # Unterschale endet 4 cm vor dem Handgelenk (Oberschale: 1,4 cm)
# ---------------- Abzug ----------------
PAD_X, PAD_Z = 55.0, -3.0
PIV_X, PIV_Z = -8.0, 10.0        # Drehpunkt 6 mm hoeher -> Zunge weg vom Handballen
# ---------------- abgeleitet ----------------
CL = 0.3
R = D_BOTTLE / 2 + CL
R_CAPB = D_CAP / 2 + 0.45
BASE_T = 4.0
AZ = BASE_T + R
HW = R + 3.0
HWF = 19.5
LIP = 4.5
RAIL_TOP = AZ + LIP
TOP = AZ + FL_H / 2 + 1.5
X_FL_BACK = -3.0 - T_FL
T_SLOT = T_FL + 0.2          # MK4: 0,2 mm enger (Platte hatte zu viel Luft)
D_PIN, H_FIX, H_ROT = 3.0, 3.3, 3.3      # Schraube M3: alle Loecher 3,3 mm, Gewinde kommt von Metallmuttern
INS_D = 4.0                              # Loch fuer Messing-Gewindeeinsatz M3 (wird eingeschmolzen)
INS_U_L = 5.7                            # Einsatz unten (Halterung)
LOCK_AF, LOCK_T = 5.5, 4.0               # Stoppmutter M3 DIN 985 oben, sitzt innen am Schieberarm
X_CAP = X_FL_BACK - GAP
X_BOT = X_CAP - L_CAP - L_BODY
PUSH_T = 11.0             # lang, damit sie auch bei vollem Hub tief unter den Ueberhaengen bleibt
LEER = 1.0                 # kaum Luft hinter dem Schieber (Flasche wird von oben eingeklickt)
X_REAR = X_BOT - PUSH_T - LEER
X_END = X_REAR - 4.0          # Rueckwand 4 mm
assert abs(S_X0 - X_END) < 0.01, (S_X0, X_END)
LINK_Z = RAIL_TOP + 9.0           # 5 mm tiefer als vorher, Arme nur noch 6 mm hoch
LIP_OP = 7.5                  # halbe Oeffnung der Ueberhaenge hinten (Scheibe hat 12,6)
PLATE_Z0 = LINK_Z             # Unterkante Querplatte des Schiebers
LIP_TOPZ = PLATE_Z0 - 0.6     # Oberkante der Ueberhaenge
ARM_S = LINK_Z - PIV_Z
X_PIN = X_BOT - PUSH_T / 2
CH0, CH1 = 19.9, 24.1      # Abzug-Wangen (4,2 mm statt 2,5)
LK0, LK1 = 16.9, 19.4      # Laschen
# Haube
W_IN_F, W_IN_R = 24.4, 21.4
H_T = 2.4
H_TOP_IN = 37.4
H_XF = 7.0
DXH = -11.0                # Flasche 11 mm laenger als bei MK1/2
H_XR = X_END + 0.5           # Haube endet buendig mit dem Gehaeuse, kein Ueberstand hinten
POSTS = (X_END + 12.0, -52.0)      # beide Rastnasen auf der Armroehre


def xcyl(r, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)


def ycyl(r, y0, y1, x, z):
    return cq.Workplane("XZ").workplane(offset=-y1).center(x, z).circle(r).extrude(y1 - y0)


def ycyl_td(r, y0, y1, x, z):
    """Loch quer (Y) als Tropfen nach oben: druckbar ohne Support."""
    c = ycyl(r, y0, y1, x, z)
    k = r / math.cos(math.radians(45))
    tri = (cq.Workplane("XZ").workplane(offset=-y1)
           .polyline([(x - r * 0.7071, z + r * 0.7071), (x, z + k), (x + r * 0.7071, z + r * 0.7071), (x, z)]).close()
           .extrude(y1 - y0))
    return c.union(tri)


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def rbox(x0, x1, y0, y1, z0, z1, r, sel=None):
    b = box(x0, x1, y0, y1, z0, z1)
    return (b.edges(sel) if sel else b.edges()).fillet(r)


def wedge(x0, x1, pts):
    return cq.Workplane("YZ").workplane(offset=x0).polyline(pts).close().extrude(x1 - x0)


def sym(y0, y1, s):
    return sorted((s * y0, s * y1))


# ---------------- Arm-Schale ----------------
def arm_ab(d):
    c = WRIST_C + (FORE_C - WRIST_C) * d / FORE_D
    b = c / 7.932
    return 1.5 * b, b


def sp(x):
    a, b = arm_ab(-x)
    ai, bi = a + S_CL - NARROW, b + S_CL
    return dict(ai=ai, bi=bi, ao=ai + S_T, bo=bi + S_T, zc=-bi)


def eloft(x0, x1, ka, kb, grow=0.0):
    p0, p1 = sp(x0), sp(x1)
    return (cq.Workplane("YZ").workplane(offset=x0).center(0, p0["zc"])
            .ellipse(p0[ka] + grow, p0[kb] + grow)
            .workplane(offset=x1 - x0).center(0, p1["zc"] - p0["zc"])
            .ellipse(p1[ka] + grow, p1[kb] + grow).loft(combine=True))


def zline(x):
    p0, p1 = sp(S_X0), sp(S_X1)
    return p0["zc"] + (p1["zc"] - p0["zc"]) * (x - S_X0) / (S_X1 - S_X0)


def band(dz0, dz1, yside=0):
    """Bereich zwischen zwei Parallelen zur Trennlinie (Seitenansicht)."""
    xa, xb = S_X0 - 10, S_X1 + 10
    w = cq.Workplane("XZ").polyline([(xa, zline(xa) + dz0), (xb, zline(xb) + dz0),
                                     (xb, zline(xb) + dz1), (xa, zline(xa) + dz1)]).close()
    b = w.extrude(150, both=True)
    if yside:
        b = b.intersect(box(S_X0 - 20, S_X1 + 20, *sym(0, 200, yside), -300, 300))
    return b


def shell():
    return eloft(S_X0, S_X1, "ao", "bo").cut(eloft(S_X0 - 1, S_X1 + 1, "ai", "bi"))


def hinge_axis():
    p0, p1 = sp(S_X0), sp(S_X1)
    return (cq.Vector(S_X0, -(p0["ao"] + 0.6), p0["zc"]), cq.Vector(S_X1, -(p1["ao"] + 0.6), p1["zc"]))


def axis_cyl(r, t0, t1):
    a, b = hinge_axis()
    d = b - a
    return cq.Workplane(obj=cq.Solid.makeCylinder(r, d.Length * (t1 - t0), a + d * t0, d.normalized()))


N_KN = 7
SEGS = [(i / N_KN, (i + 1) / N_KN) for i in range(N_KN)]
LIP_H, LIP_T, REC = 7.0, 1.4, 1.55       # Verschluss-Lippe


def ring_band(g0, g1):
    """Schalenbereich zwischen Aussenkontur-g0 und Aussenkontur-g1 (g0 > g1)."""
    return eloft(S_X0 - 1, S_X1 + 1, "ao", "bo", grow=-g1).cut(eloft(S_X0 - 2, S_X1 + 2, "ao", "bo", grow=-g0))


# ---------------- Verschluss Daumenseite ----------------
# CLOSURE = "rast": Lippe mit Rastwulst wie MK3.  "gummi": Lippe ohne Wulst + 2 Knopfpaare fuer ein Gummiband.
import os
CLOSURE = os.environ.get("WS_CLOSURE", "rast")
HAUBE = os.environ.get("WS_HAUBE", "0") == "1"
KNOPF_X = (-84.0, -56.0)
KNOPF_V = 10.5                # Knopfmitte so weit ueber / unter der Trennlinie


def _place(shape, xc):
    return shape.translate((xc, max(sp(xc - 6)["ao"], sp(xc + 6)["ao"]), zline(xc)))


def knopf(xc, up):
    """Pilzknopf fuer das Gummiband: Stiel + Kopf als Raute (stehend ohne Stuetzen druckbar)."""
    v = KNOPF_V if up else -KNOPF_V
    def raute(r, u0, u1):
        return (cq.Workplane("XZ").workplane(offset=-u1)
                .polyline([(-r, v), (0, v + r), (r, v), (0, v - r)]).close().extrude(u1 - u0))
    k = raute(2.6, -4.0, 4.5).union(raute(4.2, 4.5, 6.0))
    try:
        f = k.faces(">Y").edges().chamfer(0.5)
        if f.val().isValid():
            k = f
    except Exception:
        pass
    return _place(k, xc)


WING_Y = 26.0                 # Gummiband-Variante: Auflageflaechen bis hierhin
BAND_W = 32.0                 # Kanal fuer 30-mm-Stoffgummiband (Ring, ueber die Hand gezogen)
BAND_PAD = 3.5                # Hoehe des Tunnels fuers Band (Naht liegt mit drin)
BAND_FLOOR = 1.2              # Boden unter dem Tunnel, liegt auf der Haut
N_BAND = int(os.environ.get("WS_BAENDER", "2"))
BAND_X = ((X_END + 2 + BAND_W / 2, -10.0 - BAND_W / 2) if N_BAND == 2 else ((X_END - 8.0) / 2,))


def rastpfosten(top):
    """Rastpfosten fuer die Haube (nur Varianten mit Haube)."""
    for xp in POSTS:
        wi = w_in(xp)
        for s in (1, -1):
            top = top.union(rbox(xp - 4, xp + 4, *sym(wi - 2.6, wi - 0.15, s), -12, 6, 1.0, "|Z"))
            top = top.union(wedge(xp - 3, xp + 3, [(s * (wi - 0.2), 1.5), (s * (wi + 0.55), 2.6),
                                                   (s * (wi + 0.55), 3.4), (s * (wi - 0.2), 4.5)]))
    return top


def _gummi_basis(body):
    """Ohne Armschale: gewoelbte Fluegel auf dem Unterarm. Darunter Polster, dazwischen Kanaele,
    durch die das Stoffgummiband quer unter der Halterung durchlaeuft."""
    shell_ = xcyl(R_ARM + 3.0, X_END, -8.0, 0, -R_ARM).cut(xcyl(R_ARM, X_END - 1, 0, 0, -R_ARM))
    body = body.union(shell_.intersect(box(X_END, -8.0, -WING_Y, WING_Y, -12.0, 0.5)))
    pad = xcyl(R_ARM, X_END, -8.0, 0, -R_ARM).cut(xcyl(R_ARM - BAND_PAD - BAND_FLOOR, X_END - 1, 0, 0, -R_ARM))
    pad = pad.intersect(box(X_END, -8.0, -WING_Y, WING_Y, -15.0, 0.5))
    for xc in BAND_X:
        pad = pad.cut(xcyl(R_ARM, xc - BAND_W / 2, xc + BAND_W / 2, 0, -R_ARM).cut(xcyl(R_ARM - BAND_PAD, xc - 20, xc + 20, 0, -R_ARM)))   # Tunnel, unten bleibt der Boden
    body = body.union(pad)
    try:
        f = body.edges(cq.selectors.BoxSelector((X_END - 1, WING_Y - 0.5, -16), (0, WING_Y + 0.5, 1))).fillet(1.2)
        if f.val().isValid():
            body = f
        f = body.edges(cq.selectors.BoxSelector((X_END - 1, -WING_Y - 0.5, -16), (0, -WING_Y + 0.5, 1))).fillet(1.2)
        if f.val().isValid():
            body = f
    except Exception:
        pass
    if HAUBE:
        body = rastpfosten(body)
    return body.cut(xcyl(R_ARM - BAND_PAD - BAND_FLOOR, X_END - 1, 1, 0, -R_ARM))


def flare(c, x_edge, d):
    """Innenkante am Arm abrunden: Innenflaeche weitet sich zum Rand hin auf (d=+1 vorne, -1 hinten)."""
    p = sp(x_edge)
    secs = [(0.0, 1.5), (0.8, 0.85), (1.8, 0.35), (3.2, 0.0)]
    wp = cq.Workplane("YZ").workplane(offset=x_edge - d * 1.0).center(0, p["zc"]).ellipse(p["ai"] + 1.5 + 0.6, p["bi"] + 1.5 + 0.6)
    prev = x_edge - d * 1.0
    for off, g in secs:
        xs = x_edge + d * off
        q = sp(xs)
        wp = wp.workplane(offset=xs - prev).ellipse(q["ai"] + g, q["bi"] + g)
        prev = xs
    return c.cut(wp.loft(combine=True, ruled=False).intersect(box(-300, 300, -200, 200, -300, 2.0)))   # nur an der Armkante, nicht an den Bettwaenden


# ---------------- Halterung (Oberschale) ----------------
def halterung():
    arm = xcyl(R_ARM, X_END - 1, 1, 0, -R_ARM)
    body = rbox(X_END, 0, -HW, HW, -9, RAIL_TOP, 2.5, "|X")     # Rueckseite plan, nur Laengskanten rund
    # Kopf vorne: ein Block bis TOP, weich aus dem Flaschenbett herausgeformt (Loft statt Keile und Stufen)
    HEAD_TOP = LINK_Z - 5.0 - 0.6                                  # Augen der Schieberarme laufen knapp darueber
    body = body.union(rbox(-16, 0, -HWF, HWF, -9, HEAD_TOP, 2.5, "|X"))
    secs = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        e = t * t * (3 - 2 * t)                                   # weicher Anfang und Ende
        x = -30.0 + 14.0 * t
        hw_, zt_ = HW + (HWF - HW) * e, RAIL_TOP + (HEAD_TOP - RAIL_TOP) * e
        wr = cq.Workplane("YZ").workplane(offset=x).center(0, (zt_ - 9) / 2).rect(2 * hw_, zt_ + 9).val()
        secs.append(wr.fillet2D(2.5, wr.Vertices()))
    body = body.union(cq.Workplane(obj=cq.Solid.makeLoft(secs, False)))
    body = body.cut(arm)
    if CLOSURE == "gummi":
        return _halter_rest(_gummi_basis(body))
    top = shell().cut(band(-300, 0.2))
    # Scharnier
    for i, (t0, t1) in enumerate(SEGS):
        if i % 2 == 0:
            top = top.union(axis_cyl(2.8, t0 + (0.004 if i else 0), t1 - (0.004 if i < N_KN - 1 else 0)))
        else:
            top = top.cut(axis_cyl(3.2, t0 - 0.002, t1 + 0.002))
    # Absatz fuer die Lippe der Unterschale (Daumenseite) + Rastnut
    top = top.cut(ring_band(REC, -1).intersect(band(-1, LIP_H + 0.3, 1)))
    if CLOSURE == "rast":
        top = top.cut(ring_band(REC + 0.45, REC - 0.1).intersect(band(3.4, 5.2, 1)))
        xg = -60.0
        pg = sp(xg)
        top = top.cut(cq.Workplane("XY").sphere(6.0).translate((xg, pg["ao"] + 4.6, zline(xg) + LIP_H + 1.0)))
    else:
        for xc in KNOPF_X:
            top = top.union(knopf(xc, True))
    if HAUBE:
        top = rastpfosten(top)
    body = body.union(top)
    body = body.cut(eloft(S_X0 - 1, S_X1 + 1, "ai", "bi"))
    body = flare(flare(body, S_X1, 1), X_END, -1)        # Innenkanten am Arm abgerundet
    body = body.cut(axis_cyl(1.0, -0.05, 1.05))
    return _halter_rest(body)


def _halter_rest(body):
    # Flaschenbett
    XS = -3 - T_SLOT + 0.05                     # Bett bis an den Plattenschlitz (Ring faehrt 4 mm vor)
    body = body.cut(xcyl(R, X_REAR, XS, 0, AZ))
    op = math.sqrt(R ** 2 - LIP ** 2)
    body = body.cut(box(X_REAR, -40, -op, op, AZ, TOP + 10))
    body = body.cut(box(-40, XS, -R, R, AZ, TOP + 10))
    for sg in (1, -1):                                   # Bettkante laeuft schraeg aus statt Stufe
        body = body.cut(cq.Workplane("XY").workplane(offset=AZ).polyline(
            [(-48, sg * op), (-40, sg * R), (-40, sg * (op - 1)), (-48, sg * (op - 1))]).close().extrude(TOP + 10 - AZ))
    rh = D_HUB / 2 + 0.6                         # Hubzone durch die Wand
    body = body.cut(xcyl(rh, -6.5, -3 - T_SLOT + 0.05, 0, AZ))
    body = body.cut(box(-6.5, -3 - T_SLOT + 0.05, -rh, rh, AZ, TOP + 10))
    # Schlitz fuer die Platte: senkrecht, oben offen -> kein Support
    body = body.cut(box(-3 - T_SLOT, -3, -FL_W / 2 - 0.5, FL_W / 2 + 0.5,
                        AZ - FL_H / 2 - 0.5, TOP + 10))
    body = body.cut(xcyl(D_RING / 2 + 0.5, -3 - T_SLOT - 0.05, -4.85, 0, AZ))   # Platz fuer den Ring bei vollem Hub
    rn = D_NOZZLE / 2 + 0.9                      # Duese + Ring fuer die Schutzkappe
    body = body.cut(xcyl(rn, -3.1, 0.1, 0, AZ))
    body = body.cut(box(-3.1, 0.1, -rn, rn, AZ, TOP + 10))
    for s in (1, -1):
        body = body.cut(ycyl(INS_D / 2, *sym(HWF - INS_U_L - 0.6, HWF + 0.1, s), PIV_X, PIV_Z))   # Messing-Einsatz M3x5,7 von aussen
    # Hinten greifen die Bettwaende weit ueber die Druckscheibe (Oeffnung nur fuer den Steg des Schiebers).
    # Vorne bleibt das Bett offen: Schieber dort einlegen und nach hinten unter die Ueberhaenge schieben.
    lb = cq.Workplane("YZ").workplane(offset=X_END).center(0, (AZ + LIP_TOPZ) / 2).rect(2 * HW, LIP_TOPZ - AZ).extrude(X_BOT - 0.3 - X_END)
    lb = lb.edges("|X and >Z").fillet(1.5)
    xf = X_BOT - 0.3
    lb = lb.cut(cq.Workplane("XZ").workplane(offset=-HW - 1).polyline(
        [(xf - 2.5, LIP_TOPZ + 0.01), (xf + 0.01, LIP_TOPZ + 0.01), (xf + 0.01, LIP_TOPZ - 2.5)]).close().extrude(2 * HW + 2))   # Vorderkante abgeschraegt
    body = body.union(lb)
    body = body.cut(xcyl(R, X_REAR, X_BOT - 0.3, 0, AZ)).cut(box(X_REAR, X_BOT, -LIP_OP, LIP_OP, AZ, 60))
    for sg in (1, -1):                                     # Oeffnung oben angefast, keine scharfen Spitzen
        body = body.cut(cq.Workplane("YZ").workplane(offset=X_REAR).polyline(
            [(sg * (LIP_OP - 0.01), LIP_TOPZ - 1.2), (sg * (LIP_OP + 1.2), LIP_TOPZ + 0.01), (sg * (LIP_OP - 0.01), LIP_TOPZ + 0.01)]).close().extrude(X_BOT - X_REAR))
    return body.cut(box(-300, X_END, -200, 200, -300, 300))     # hinten exakt plan (Standflaeche beim Druck)


# ---------------- Schieber + Arme (ein Teil) ----------------
def slot_y(y0, y1, x, z, w, h):
    """Langloch quer (Y), senkrecht, beide Enden rund (MK4: keine Tropfenform)."""
    r = w / 2
    s_ = box(x - r, x + r, y0, y1, z - (h / 2 - r), z + (h / 2 - r))
    return s_.union(ycyl(r, y0, y1, x, z + h / 2 - r)).union(ycyl(r, y0, y1, x, z - (h / 2 - r)))
    k = r / math.cos(math.radians(45))
    zl = z - (h / 2 - r)
    tri = (cq.Workplane("XZ").workplane(offset=-y1)
           .polyline([(x - r * 0.7071, zl - r * 0.7071), (x, zl - k), (x + r * 0.7071, zl - r * 0.7071), (x, zl)]).close()
           .extrude(y1 - y0))
    return s_.union(tri)


ARM_X1 = PIV_X + 4.5


def schieber():
    """Runde Druckscheibe (Kraft gleichmaessig auf den Flaschenboden) + Querjoch + zwei Arme.
    Oberseite ganz flach: kopfueber drucken, kein Support. Ecken mit Dreiecks-Verstaerkungen."""
    x0, x1 = X_BOT - PUSH_T, X_BOT
    zb, zt = LINK_Z - 3, LINK_Z + 3
    rd = R - 0.45
    c45 = rd * 0.7071
    p = xcyl(rd, x0, x1, 0, AZ)
    wy = LIP_OP - 1.0                                                               # Steg passt durch die Ueberhaenge
    p = p.union(wedge(x0, x1, [(-c45, AZ + c45), (c45, AZ + c45), (wy, AZ + c45 + (c45 - wy)), (wy, PLATE_Z0 + 0.5),
                               (-wy, PLATE_Z0 + 0.5), (-wy, AZ + c45 + (c45 - wy))]))   # 45 Grad, dann senkrecht
    p = p.union(rbox(x0, x1, -LK1, LK1, PLATE_Z0, zt, 1.2, "|X"))                  # Querplatte ueber den Ueberhaengen
    for s in (1, -1):
        p = p.union(rbox(x0, ARM_X1, *sym(LK0, LK1, s), zb, zt, 1.0, "|Y"))
        p = p.union(ycyl(5.0, *sym(LK0, LK1, s), PIV_X, LINK_Z))                       # Auge um das Langloch
        p = p.union(box(PIV_X - 12, PIV_X, *sym(LK0, LK1, s), LINK_Z - 5.0, zt))         # Auge sauber anbinden
        tri = (cq.Workplane("XY").workplane(offset=PLATE_Z0)
               .polyline([(x1 - 0.5, s * LK0), (x1 + 14, s * LK0), (x1 - 0.5, s * (LK0 - 8))]).close().extrude(zt - PLATE_Z0))
        p = p.union(tri)                                                                 # Ecke Joch/Arm
        p = p.cut(slot_y(*sym(LK0 - 1, LK1 + 1, s), PIV_X, LINK_Z, 3.4, 3.4 + 1.4))
    return p.cut(box(x0 - 5, 20, -40, 40, zt, zt + 20))


def lasche():
    return None


def lasche_at(dx, s):
    return None


# ---------------- Abzug ----------------
def sec_rr(w, h, r):
    return cq.Sketch().rect(w, h).vertices().fillet(min(r, w / 2 - 0.01, h / 2 - 0.01))


GUSS_X = 20.0             # so weit laufen die Wangen als Rippen auf die Zunge
ZB = PIV_Z - 5.0          # flache Unterseite des ganzen Abzugs (liegt beim Drucken auf)
PAD_X = 62.0
# x, Dicke  (Unterseite ueberall ZB)
ZPROF = [(2.5, 4.8), (10, 4.8), (20, 4.8), (30, 5.0), (40, 5.0), (55, 5.0), (70, 5.0), (80, 5.0)]   # vorne flach unter der Duese


def _zband():
    x0 = ZPROF[0][0]
    sks = [cq.Sketch().rect(90, t).moved(cq.Location(cq.Vector(0, ZB + t / 2, x - x0))) for x, t in ZPROF]
    return cq.Workplane("YZ").workplane(offset=x0).placeSketch(*sks).loft()


def _plan():
    k = (79.0 - 14) / (87.0 - 14)                 # 8 mm kuerzer als MK2/MK3a
    half = [(2.5, CH1), (12, CH1), (GUSS_X, CH1 - 0.3), (27, 18.0)] + [(14 + (x - 14) * k, y) for x, y in
            ((36, 13.4), (44, 12.0), (52, 12.6), (62, 14.2), (72, 14.4), (80, 12.0), (85, 7.0))]
    pts = half + [(79.0, 0.0)] + [(x, -y) for x, y in reversed(half)]
    return cq.Workplane("XY").workplane(offset=-30).spline(pts, includeCurrent=False).close().extrude(60)


def zunge():
    z = _zband().intersect(_plan())
    try:
        f = z.faces(">Z").edges().fillet(1.6)
        if f.val().isValid():
            z = f
    except Exception:
        pass
    try:
        f = z.faces("<Z").edges().chamfer(0.5)
        if f.val().isValid():
            z = f
    except Exception:
        pass
    return z


def wange(s):
    y0, y1 = sym(CH0, CH1, s)
    # breiter, dicker Drehpunkt; Unterseite flach (Druckbett)
    prof = (cq.Workplane("XZ").workplane(offset=-y1)
            .moveTo(PIV_X - 6.5, ZB).lineTo(GUSS_X, ZB).lineTo(GUSS_X, ZB + 4.8)     # Rippe laeuft auf die Zunge
            .lineTo(6.5, ZB + 9.0).lineTo(PIV_X + 11, ZB + 11.0)
            .threePointArc((PIV_X + 6.0, LINK_Z - 11), (PIV_X + 4.6, LINK_Z))
            .threePointArc((PIV_X, LINK_Z + 4.6), (PIV_X - 4.6, LINK_Z))
            .lineTo(PIV_X - 6.5, PIV_Z + 4).close().extrude(y1 - y0))
    try:
        prof = prof.edges("|Y").fillet(1.2)
    except Exception:
        pass
    try:
        prof = prof.faces("<Y or >Y").edges().fillet(0.8)
    except Exception:
        pass
    return prof


def abzug(angle=0.0):
    a = zunge().union(wange(1)).union(wange(-1))
    # Wangen oben aussen der Haubenrundung anpassen (0,5 mm Luft)
    yc, zc, rr = W_IN_F - 4.6, H_TOP_IN - 4.6, 4.1
    for sg in (1, -1):
        reg = box(-30, 15, *sym(yc, 40, sg), zc, 50).cut(xcyl(rr, -31, 16, sg * yc, zc))
        a = a.cut(reg)
    a = a.cut(ycyl(H_ROT / 2, -30, 30, PIV_X, PIV_Z))        # dreht auf der Achsschraube
    a = a.cut(ycyl(H_FIX / 2, -30, 30, PIV_X, LINK_Z))       # Schraube geht durch die Wange, laeuft im Langloch
    pass                                                     # oben: Schraube M3x14 durch, Stoppmutter innen am Schieberarm   # Messing-Einsatz M3x4 von aussen
    if angle:
        a = a.rotate((PIV_X, 0, PIV_Z), (PIV_X, 1, PIV_Z), angle)
    return a


# ---------------- Haube ----------------
def w_in(x):
    if x >= -14:
        return W_IN_F
    if x <= H_XR:
        return W_IN_R
    return W_IN_R + (W_IN_F - W_IN_R) * (x - H_XR) / (-14 - H_XR)


CROWN = 2.2


def hood_sec(wp, w, zt, r, crown):
    """Querschnitt: senkrechte Seiten, runde Ecken, leicht gewoelbtes Dach."""
    zb = -22.0
    k = 1 - math.cos(math.radians(45))
    return (wp.moveTo(-w, zb).lineTo(w, zb).lineTo(w, zt - r)
            .threePointArc((w - r * k, zt - r * k), (w - r, zt))
            .threePointArc((0, zt + crown), (-(w - r), zt))
            .threePointArc((-(w - r * k), zt - r * k), (-w, zt - r)).close())


def hood_solid(off):
    """off = 0 aussen, H_T innen. Vorne gerade, Mitte leicht konisch, Heck weich auslaufend."""
    wt = H_T - off
    top = H_TOP_IN + wt
    r = 7 - off
    xm = H_XR + 8.0
    front = hood_sec(cq.Workplane("YZ").workplane(offset=-14), W_IN_F + wt, top, r, CROWN).extrude(H_XF - off + 14)
    wp = cq.Workplane("YZ").workplane(offset=xm)
    wp = hood_sec(wp, w_in(xm) + wt, top, r, CROWN)
    wp = hood_sec(wp.workplane(offset=-14 - xm), W_IN_F + wt, top, r, CROWN)
    mid = wp.loft(ruled=True)
    tail_secs = [(H_XR - 6.5 + off * 0.8, 9.5 - off, 16 - off, 0.3), (H_XR - 4.5 + off * 0.6, 15 - off, 24 - off, 1.0),
                 (H_XR - 2.5 + off * 0.4, 19.5 - off, 31 - off, 1.8), (H_XR, w_in(H_XR) + wt, top - 0.4, CROWN),
                 (xm, w_in(xm) + wt, top, CROWN)]
    wp = cq.Workplane("YZ").workplane(offset=tail_secs[0][0])
    prev = tail_secs[0][0]
    for i, (x, w, zt, cr) in enumerate(tail_secs):
        if i:
            wp = wp.workplane(offset=x - prev)
        wp = hood_sec(wp, w, zt, min(r, w - 0.5, (zt + 22) / 2 - 0.5), cr)
        prev = x
    tail = wp.loft()
    return tail.union(mid).union(front)


def haube(lift=0.0):
    o = hood_solid(0)
    try:
        o = o.faces(">X").edges().fillet(2.0)
    except Exception as e:
        print("Front-Rundung:", e)
    h = o.cut(hood_solid(H_T))
    sl = eloft(S_X0 - 6, 12, "ao", "bo", grow=0.4)
    h = h.cut(sl).cut(box(-160, 20, -60, 60, -80, -6))
    # Maul vorne (Abzug + Duese, Haube nach oben abnehmbar)
    h = h.cut(rbox(-1, 25, -24.6, 24.6, -30, ZB + 11.5, 1.5, "|X"))
    h = h.cut(box(-1, 20, -7.6, 7.6, 0, AZ)).cut(xcyl(7.6, -1, 20, 0, AZ))
    # Niederhalter Platte + Flasche
    h = h.union(box(-4.8, -3.4, -12, 12, AZ + FL_H / 2 + 0.4, H_TOP_IN + CROWN + 0.6))
    h = h.union(box(X_BOT + 8, -12, -2.5, 2.5, AZ + R - 0.3 + 0.4 + 0.3, H_TOP_IN + CROWN + 0.6))
    # Rastmulden innen (aussen unsichtbar)
    for xp in POSTS:
        wi = w_in(xp)
        for s in (1, -1):
            h = h.cut(box(xp - 3.6, xp + 3.6, *sym(wi - 0.3, wi + 0.85, s), 1.2, 4.8))
    if lift:
        h = h.translate((0, 0, lift))
    return h


# ---------------- Unterschale ----------------
def unterschale(angle=0.0):
    c = shell().intersect(band(-300, -0.2))
    for i, (t0, t1) in enumerate(SEGS):
        if i % 2 == 1:
            c = c.union(axis_cyl(2.8, t0 + 0.004, t1 - 0.004))
        else:
            c = c.cut(axis_cyl(3.2, t0 - 0.002 - (0.05 if i == 0 else 0),
                               t1 + 0.002 + (0.05 if i == N_KN - 1 else 0)))
    # Lippe (Daumenseite) mit Rastwulst (gestuft = Rampe)
    c = c.union(ring_band(LIP_T, 0).intersect(band(-0.3, LIP_H, 1)))
    if CLOSURE == "rast":
        for g, z0, z1 in ((LIP_T + 0.4, 4.4, 5.0), (LIP_T + 0.27, 4.0, 4.4), (LIP_T + 0.13, 3.6, 4.0)):
            c = c.union(ring_band(g, LIP_T - 0.05).intersect(band(z0, z1, 1)))
    else:
        for xc in KNOPF_X:
            c = c.union(knopf(xc, False))
    c = c.cut(eloft(S_X0 - 1, S_X1 + 1, "ai", "bi"))
    c = c.cut(axis_cyl(1.0, -0.05, 1.05))
    c = c.cut(box(U_X1, 60, -200, 200, -300, 300))      # vorne kuerzer: mehr Freiheit fuers Handgelenk
    c = c.cut(box(-300, X_END, -200, 200, -300, 300))   # hinten exakt plan (Standflaeche beim Druck)
    c = flare(flare(c, U_X1, 1), X_END, -1)              # Innenkanten am Arm abgerundet
    try:
        f = c.faces(">X").edges().fillet(0.8)
        if f.val().isValid():
            c = f
    except Exception:
        pass
    if angle:
        a, b = hinge_axis()
        c = c.rotate(a.toTuple(), b.toTuple(), -angle)
    return c


def flasche_koerper():
    """Glas + Deckel + glatter Ring (bewegt sich beim Spruehen nach vorn)."""
    g = xcyl(D_BOTTLE / 2, X_BOT, X_BOT + L_BODY, 0, AZ)
    try:
        g = g.faces("<X").edges().fillet(2.5)
    except Exception:
        pass
    g = g.union(xcyl(D_CAP / 2, X_BOT + L_BODY, X_CAP, 0, AZ))
    return g.union(xcyl(D_RING / 2, X_CAP, X_CAP + L_RING, 0, AZ))


def flasche_kopf():
    """Hubzone + ovale Platte + Duese (steht fest im Schlitz)."""
    k = xcyl(D_HUB / 2, X_CAP + L_RING, X_FL_BACK + 0.05, 0, AZ)
    pl = cq.Workplane("YZ").workplane(offset=X_FL_BACK).center(0, AZ).ellipse(FL_W / 2, FL_H / 2).extrude(T_FL)
    k = k.union(pl)
    noz = (cq.Workplane("YZ").workplane(offset=-3).center(0, AZ).circle(D_NOZZLE / 2)
           .workplane(offset=L_NOZ).circle(D_TIP / 2).loft())
    try:
        noz = noz.faces(">X").edges().fillet(1.2)
    except Exception:
        pass
    return k.union(noz)


def flasche():
    return flasche_koerper().union(flasche_kopf())


def push_dx(angle):
    return ARM_S * math.sin(math.radians(angle))


def blende():
    x0, x1 = H_XF - 1.5, 21.0
    outer = (cq.Workplane("YZ").workplane(offset=x0).center(0, AZ).circle(11.2)
             .workplane(offset=x1 - x0).circle(9.2).loft())
    inner = cq.Workplane("YZ").workplane(offset=x0 - 1).center(0, AZ).circle(7.6).extrude(x1 - x0 + 2)
    b = outer.cut(inner).intersect(box(x0 - 1, x1 + 1, -20, 20, AZ - 0.5, 60))
    try:
        c = b.faces(">X").edges().chamfer(0.6)
        if c.val().isValid():
            b = c
    except Exception:
        pass
    return b


_haube0 = haube


def haube(lift=0.0):
    h = _haube0(0).union(blende())
    if CLOSURE == "gummi":
        h = h.cut(xcyl(R_ARM + 3.3, X_END - 5, 5, 0, -R_ARM))       # liegt auf den Fluegeln auf
        h = h.cut(xcyl(R_ARM - BAND_PAD - BAND_FLOOR - 0.5, X_END - 5, 5, 0, -R_ARM))
    # MK4: Vertiefungen innen fuer die Schraubenkoepfe (Achse fest, vordere Schraube wandert mit dem Abzug)
    for sg in (1, -1):
        y0, y1 = sym(CH1 - 0.5, W_IN_F + 1.6, sg)     # nur innen, aussen bleibt die Haube zu (0,8 mm Wand)
        h = h.cut(ycyl(3.5, y0, y1, PIV_X, PIV_Z))
        for k in range(0, 15):
            a = math.radians(k)
            z = PIV_Z + ARM_S * math.cos(a)
            h = h.cut(ycyl(3.5, y0, y1, PIV_X + ARM_S * math.sin(a), z))
    return h.translate((0, 0, lift)) if lift else h


def stoppmutter():
    """M3 DIN 985 (nur Ansicht): Sechskant 2,9 mm + Kunststoffring, Achse Y, Auflageflaeche bei y=0, nach -Y."""
    hx = cq.Workplane("XZ").polygon(6, LOCK_AF / math.cos(math.pi / 6)).extrude(2.9).translate((0, 0, 0))
    ring = ycyl(2.5, -LOCK_T, -2.9, 0, 0)
    return hx.union(ring).cut(ycyl(1.5, -LOCK_T - 1, 1, 0, 0))


def einsatz(L, od=4.6):
    """Messing-Gewindeeinsatz M3 (nur Ansicht): Raendel als Ringe, innen Gewindebohrung. Oberkante bei y=0, nach -Y."""
    e = ycyl(od / 2 - 0.25, -L, 0, 0, 0)
    for k in range(3):
        y0 = -L + 0.4 + k * (L - 0.8) / 3
        e = e.union(ycyl(od / 2, y0, y0 + (L - 0.8) / 3 * 0.55, 0, 0))
    return e.cut(ycyl(1.5, -L - 1, 1, 0, 0))


def gewinde(L, d=3.0, p=0.5):
    """Metrisches Aussengewinde als echte Schraubenlinie (nur Ansicht), Achse z von 0 bis L."""
    r0 = d / 2 - 0.31
    core = cq.Workplane("XY").circle(r0 + 0.01).extrude(L)
    helix = cq.Wire.makeHelix(p, L - p, r0)
    prof = cq.Workplane("XZ").polyline([(r0 - 0.02, -0.2), (d / 2, -0.02), (d / 2, 0.02), (r0 - 0.02, 0.2)]).close()
    return core.union(prof.sweep(cq.Workplane(obj=helix), isFrenet=True))


def schraube(L, head=1.65, hr=2.85):
    """Linsenkopfschraube M3 (ISO 7380) mit Gewinde, nur zum Anzeigen: Kopf bei y=0..head, Schaft nach -Y."""
    k = ycyl(hr, 0, head, 0, 0)
    try:
        k = k.faces(">Y").edges().fillet(0.9)
    except Exception:
        pass
    k = k.cut(cq.Workplane("XZ").polygon(6, 2.0 / math.cos(math.pi / 6)).extrude(-1.2).translate((0, head + 0.01, 0)))  # Innensechskant 2 mm
    g = gewinde(L).rotate((0, 0, 0), (1, 0, 0), 90)       # z -> -y
    return k.union(g)


L_ACHSE = 10                # M3x10: Wange + Luft + Messing-Einsatz unten (5,7)
L_VORN = 14                 # M3x14: Wange + Schieberarm + Stoppmutter innen, 1 mm Ueberstand


def parts():
    d = {"1_Oberschale_Halterung": halterung(), "2_Schieber_mit_Armen": schieber(), "3_Abzug": abzug()}
    if HAUBE:
        d["5_Haube"] = haube()
    if CLOSURE != "gummi":
        d["6_Unterschale"] = unterschale()
    return d


def verschluss_teile():
    """Druckteile Hebel + Buegel (je 2x), in Einbaulage des ersten Verschlusses."""
    return hebel_local(), buegel_local()


