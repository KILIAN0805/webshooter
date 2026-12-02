"""Webshooter MK1 - komplett neu, glatt, ohne Schrift/Textur. Linker Arm, Masse in mm.
X = entlang Arm (+X zur Hand, X=0 Handgelenksfalte), Y quer (+Y Daumenseite), Z weg von der Haut.

Mechanik: Druck auf die Zunge (Handflaechenmitte) dreht den Abzug um eine Achse vorne an der
Halterung. Die oberen Enden ziehen ueber zwei innenliegende Laschen den Schieber nach vorne,
der Schieber drueckt die Flasche gegen den festen Spruehkopf.
Gehaeuse: Haube zum Abnehmen (Schnapp-Rastung), Schale rund um den Arm, Unterschale mit
Scharnier (Kleinfingerseite) und buendigem Schnappverschluss (Daumenseite).
"""
import math
import cadquery as cq

# ---------------- Flasche (gemessen) ----------------
D_BOTTLE = 83 / math.pi
D_CAP = 70 / math.pi
L_BODY, L_CAP, GAP = 45.0, 23.0, 7.0
T_FL, FL_W, FL_H = 1.0, 32.0, 17.0
D_NOZZLE = 8.0             # gemessen: Umfang 2,5 cm
STROKE = 7.0               # Annahme - nachmessen
# ---------------- Arm (16 / 21 cm) ----------------
WRIST_C, FORE_C, FORE_D = 160.0, 210.0, 120.0
R_ARM = 50.0
S_X0, S_X1 = -117.0, -14.0
S_CL, S_T = 1.5, 3.4
# ---------------- Abzug ----------------
PAD_X, PAD_Z = 55.0, -3.0
PIV_X, PIV_Z = -8.0, 1.5
# ---------------- abgeleitet ----------------
CL = 0.3
R = D_BOTTLE / 2 + CL
R_CAPB = D_CAP / 2 + 0.45
BASE_T = 4.0
AZ = BASE_T + R
HW = R + 3.0
HWF = FL_W / 2 + 0.5 + 3.0
LIP = 4.5
RAIL_TOP = AZ + LIP
TOP = AZ + FL_H / 2 + 1.5
X_FL_BACK = -3.0 - T_FL
X_CAP = X_FL_BACK - GAP
X_BOT = X_CAP - L_CAP - L_BODY
PUSH_T = 8.0
LEER = 4.5                 # Leerweg nach hinten
X_REAR = X_BOT - PUSH_T - LEER
X_END = X_REAR - 3.0
LINK_Z = RAIL_TOP + 8.0
ARM_S = LINK_Z - PIV_Z
X_PIN = X_BOT - PUSH_T / 2
CH0, CH1 = 19.9, 22.4      # Abzug-Wangen
LK0, LK1 = 16.9, 19.4      # Laschen
# Haube
W_IN_F, W_IN_R = 24.4, 21.4
H_T = 2.4
H_TOP_IN = 35.4
H_XF = 7.0
H_XR = -98.0
POSTS = (-82.0, -30.0)


def xcyl(r, x0, x1, y=0.0, z=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)


def ycyl(r, y0, y1, x, z):
    return cq.Workplane("XZ").workplane(offset=-y1).center(x, z).circle(r).extrude(y1 - y0)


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
    ai, bi = a + S_CL, b + S_CL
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


# ---------------- Halterung (Oberschale) ----------------
def halterung():
    arm = xcyl(R_ARM, X_END - 1, 1, 0, -R_ARM)
    body = rbox(X_END, 0, -HW, HW, -9, RAIL_TOP, 2.5)
    body = body.union(rbox(-16, 0, -HWF, HWF, -9, RAIL_TOP, 2.5))
    body = body.union(rbox(-6.4, 0, -HWF, HWF, -9, TOP, 2.0))
    body = body.cut(arm)
    top = shell().cut(band(-300, 0.2))
    # Scharnier
    for i, (t0, t1) in enumerate(SEGS):
        if i % 2 == 0:
            top = top.union(axis_cyl(2.8, t0 + (0.004 if i else 0), t1 - (0.004 if i < N_KN - 1 else 0)))
        else:
            top = top.cut(axis_cyl(3.2, t0 - 0.002, t1 + 0.002))
    # Absatz fuer die Lippe der Unterschale (Daumenseite) + Rastnut
    top = top.cut(ring_band(REC, -1).intersect(band(-1, LIP_H + 0.3, 1)))
    top = top.cut(ring_band(REC + 0.45, REC - 0.1).intersect(band(3.4, 5.2, 1)))
    # Griffmulde zum Oeffnen
    xg = -60.0
    pg = sp(xg)
    top = top.cut(cq.Workplane("XY").sphere(6.0).translate((xg, pg["ao"] + 4.6, zline(xg) + LIP_H + 1.0)))
    # Rastpfosten fuer die Haube
    for xp in POSTS:
        wi = w_in(xp)
        for s in (1, -1):
            top = top.union(rbox(xp - 4, xp + 4, *sym(wi - 2.6, wi - 0.15, s), -12, 6, 1.0, "|Z"))
            top = top.union(wedge(xp - 3, xp + 3, [(s * (wi - 0.2), 1.5), (s * (wi + 0.55), 2.6),
                                                   (s * (wi + 0.55), 3.4), (s * (wi - 0.2), 4.5)]))
    body = body.union(top)
    body = body.cut(eloft(S_X0 - 1, S_X1 + 1, "ai", "bi"))
    body = body.cut(axis_cyl(1.0, -0.05, 1.05))
    # Flaschenbett
    body = body.cut(xcyl(R, X_REAR, -6.4, 0, AZ))
    op = math.sqrt(R ** 2 - LIP ** 2)
    body = body.cut(box(X_REAR, -40, -op, op, AZ, TOP + 10))
    body = body.cut(box(-40, -6.4, -R, R, AZ, TOP + 10))
    body = body.cut(xcyl(R_CAPB, -6.5, -4.3, 0, AZ))
    body = body.cut(box(-6.5, -4.3, -R_CAPB, R_CAPB, AZ, TOP + 10))
    body = body.cut(box(-3 - T_FL - 0.4, -3, -FL_W / 2 - 0.5, FL_W / 2 + 0.5,
                        AZ - FL_H / 2 - 0.4, TOP + 10))
    rn = D_NOZZLE / 2 + 0.3
    body = body.cut(xcyl(rn, -3.1, 0.1, 0, AZ))
    body = body.cut(box(-3.1, 0.1, -rn, rn, AZ, TOP + 10))
    for s in (1, -1):
        body = body.cut(box(-17, 1, *sym(LK0 - 0.2, LK1 + 0.3, s), 24.4, 40))     # Laschenkanal
        body = body.cut(ycyl(1.4, *sym(13.5, HWF + 0.1, s), PIV_X, PIV_Z))     # Achse (M3)
    return body


# ---------------- Schieber + Laschen ----------------
def schieber():
    p = xcyl(R - 0.2, X_BOT - PUSH_T, X_BOT, 0, AZ).edges().chamfer(0.6)
    p = p.union(rbox(X_BOT - PUSH_T, X_BOT, -HW, HW, LINK_Z - 3.5, LINK_Z + 3.5, 2.0))
    p = p.union(box(X_BOT - PUSH_T, X_BOT, -4, 4, AZ, LINK_Z))
    for s in (1, -1):
        p = p.cut(ycyl(1.4, *sym(HW - 8, HW + 0.1, s), X_PIN, LINK_Z))
    return p


def lasche():
    L = PIV_X - X_PIN
    l = rbox(-4, L + 4, 0, LK1 - LK0, -4, 4, 3.9, "|Y")
    return l.cut(ycyl(1.4, -1, 4, L, 0)).cut(ycyl(1.65, -1, 4, 0, 0))


def lasche_at(dx, s):
    """Lasche in Position; dx = Weg des Schiebers. Leicht geneigt, weil der obere
    Abzugspunkt beim Drehen etwas sinkt."""
    a = math.degrees(math.asin(max(-1, min(1, dx / ARM_S))))
    xf = PIV_X + ARM_S * math.sin(math.radians(a))
    zf = PIV_Z + ARM_S * math.cos(math.radians(a))
    xr = X_PIN + dx
    tilt = math.degrees(math.atan2(zf - LINK_Z, xf - xr))
    y0 = LK0 if s > 0 else -LK1
    return lasche().rotate((0, 0, 0), (0, 1, 0), -tilt).translate((xr, y0, LINK_Z))


# ---------------- Abzug ----------------
def sec_rr(w, h, r):
    return cq.Sketch().rect(w, h).vertices().fillet(min(r, w / 2 - 0.01, h / 2 - 0.01))


TONGUE = [  # x, Breite, Dicke, z-Mitte
    (2.5, 2 * CH1, 6.0, 3.6), (10, 40, 5.4, 4.0), (20, 32, 4.8, 3.9), (30, 25, 4.6, 2.6),
    (40, 24, 4.8, -0.2), (48, 28, 5.0, -2.4), (56, 30, 5.0, -3.0), (64, 26, 5.0, -3.0), (70, 14, 4.8, -3.0)]


def zunge():
    wp = cq.Workplane("YZ").workplane(offset=TONGUE[0][0])
    sks = []
    for x, w, t, zc in TONGUE:
        sks.append(sec_rr(w, t, t / 2 - 0.05).moved(cq.Location(cq.Vector(0, zc, x - TONGUE[0][0]))))
    z = wp.placeSketch(*sks).loft()
    # flache Mulde fuer die Finger
    z = z.cut(cq.Workplane("XY").sphere(70).translate((PAD_X + 2, 0, PAD_Z + 2.4 + 70 - 1.1)))
    return z


def wange(s):
    y0, y1 = sym(CH0, CH1, s)
    prof = (cq.Workplane("XZ").workplane(offset=-y1)
            .moveTo(PIV_X - 5, PIV_Z)
            .threePointArc((PIV_X, PIV_Z - 5), (PIV_X + 5, PIV_Z - 1.6))
            .lineTo(5.0, 0.6).lineTo(5.0, 6.6).lineTo(PIV_X + 9, 7.5)
            .threePointArc((PIV_X + 4.6, 14), (PIV_X + 3.6, LINK_Z))
            .threePointArc((PIV_X, LINK_Z + 3.6), (PIV_X - 3.6, LINK_Z))
            .lineTo(PIV_X - 5, PIV_Z).close().extrude(y1 - y0))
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
    a = a.cut(ycyl(1.65, -30, 30, PIV_X, PIV_Z))
    a = a.cut(ycyl(1.65, -30, 30, PIV_X, LINK_Z))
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
    xm = -90.0
    front = hood_sec(cq.Workplane("YZ").workplane(offset=-14), W_IN_F + wt, top, r, CROWN).extrude(H_XF - off + 14)
    wp = cq.Workplane("YZ").workplane(offset=xm)
    wp = hood_sec(wp, w_in(xm) + wt, top, r, CROWN)
    wp = hood_sec(wp.workplane(offset=-14 - xm), W_IN_F + wt, top, r, CROWN)
    mid = wp.loft(ruled=True)
    tail_secs = [(-116.5 + off * 0.8, 8.5 - off, 13 - off, 0.3), (-112 + off * 0.6, 15 - off, 22 - off, 1.0),
                 (-106 + off * 0.4, 19.5 - off, 30.5 - off, 1.8), (-98, w_in(-98) + wt, top - 0.4, CROWN),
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
    h = h.cut(sl).cut(box(-140, 20, -60, 60, -80, -6))
    # Maul vorne (Abzug + Duese, Haube nach oben abnehmbar)
    h = h.cut(rbox(-1, 20, -23.6, 23.6, -30, 10.5, 1.5, "|X"))
    h = h.cut(box(-1, 20, -6.6, 6.6, 0, AZ)).cut(xcyl(6.6, -1, 20, 0, AZ))
    # Niederhalter Spruehkopf + Flasche
    h = h.union(box(-4.2, -3.2, -12, 12, 26.4, H_TOP_IN + CROWN + 0.6))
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
    for g, z0, z1 in ((LIP_T + 0.4, 4.4, 5.0), (LIP_T + 0.27, 4.0, 4.4), (LIP_T + 0.13, 3.6, 4.0)):
        c = c.union(ring_band(g, LIP_T - 0.05).intersect(band(z0, z1, 1)))
    c = c.cut(eloft(S_X0 - 1, S_X1 + 1, "ai", "bi"))
    c = c.cut(axis_cyl(1.0, -0.05, 1.05))
    if angle:
        a, b = hinge_axis()
        c = c.rotate(a.toTuple(), b.toTuple(), -angle)
    return c


def flasche():
    f = xcyl(D_BOTTLE / 2, X_BOT, X_BOT + L_BODY, 0, AZ)
    f = f.union(xcyl(D_CAP / 2, X_BOT + L_BODY, X_CAP, 0, AZ))
    f = f.union(xcyl(4, X_CAP, X_FL_BACK, 0, AZ))
    f = f.union(box(X_FL_BACK, -3, -FL_W / 2, FL_W / 2, AZ - FL_H / 2, AZ + FL_H / 2))
    return f.union(xcyl(D_NOZZLE / 2 - 0.5, -3, 27, 0, AZ))


def push_dx(angle):
    return ARM_S * math.sin(math.radians(angle))


def parts():
    return {"1_Oberschale_Halterung": halterung(), "2_Schieber": schieber(),
            "3_Abzug": abzug(), "4_Lasche_2x_drucken": lasche(),
            "5_Haube": haube(), "6_Unterschale": unterschale()}


if __name__ == "__main__":
    import os, sys
    out = "/home/claude/outmk1s"
    os.makedirs(out, exist_ok=True)
    P = parts()
    for n, p in P.items():
        v = p.val(); bb = v.BoundingBox()
        print(n, v.isValid(), len(p.solids().vals()), "%.1f cm3" % (v.Volume() / 1000),
              [round(x, 1) for x in (bb.xlen, bb.ylen, bb.zlen)])
        cq.exporters.export(p, f"{out}/{n}.stl", tolerance=0.03, angularTolerance=0.08)
    asm = cq.Assembly()
    for n, p in P.items():
        if not n.startswith("4_"):
            asm.add(p, name=n)
    asm.add(flasche(), name="Flasche_nur_Ansicht")
    for i, s in enumerate((1, -1)):
        asm.add(lasche_at(0, s), name=f"4_Lasche_{i + 1}")
    asm.save(f"{out}/Webshooter_MK1_mit_Schrauben_Zusammenbau.step")
    print("Uebersetzung %.2f, Knopfweg %.1f mm" % ((PAD_X - PIV_X) / ARM_S,
          (PAD_X - PIV_X) * STROKE / ARM_S))
