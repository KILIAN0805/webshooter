"""Webshooter MK2 = MK1-Mechanik + längere, einteilige Zunge + Düsenblende an der Haube.
Importieren -> patcht webshooter_mk1 (gleiche Mechanik, gleiche Teilenamen)."""
import math
import cadquery as cq
import webshooter_mk1 as w

w.PAD_X = 70.0          # Druckpunkt der Zunge (MK1: 55)

# z-Verlauf der Zunge: x, z-Mitte, Dicke
ZPROF = [(2.5, 3.6, 6.0), (10, 4.0, 5.4), (20, 3.9, 4.8), (30, 2.6, 4.6), (40, -0.2, 4.8),
         (50, -2.4, 5.0), (60, -3.2, 5.0), (72, -3.5, 5.0), (88, -3.5, 5.0)]


def _zband():
    x0 = ZPROF[0][0]
    sks = [w.sec_rr(80, t, 0.5).moved(cq.Location(cq.Vector(0, zc, x - x0))) for x, zc, t in ZPROF]
    return cq.Workplane("YZ").workplane(offset=x0).placeSketch(*sks).loft()


def _plan():
    """Einteilige, lange Zunge: schmal in der Mitte, vorne breit und rund auslaufend."""
    half = [(2.5, 22.4), (8, 21.6), (14, 19.8), (22, 16.6), (32, 13.2), (42, 11.8), (52, 12.6),
            (62, 14.2), (72, 14.4), (80, 12.0), (85, 7.0)]
    pts = half + [(87.0, 0.0)] + [(x, -y) for x, y in reversed(half)]
    return (cq.Workplane("XY").workplane(offset=-30).spline(pts, includeCurrent=False).close().extrude(60))


def zunge():
    z = _zband().intersect(_plan())
    try:
        f = z.faces(">Z or <Z").edges().fillet(1.4)
        if f.val().isValid():
            z = f
    except Exception:
        pass
    return z


_haube_mk1 = w.haube


def blende():
    """Halbschale über der Düse, läuft nach vorne schmaler zu, endet vor der Düsenspitze."""
    x0, x1 = w.H_XF - 1.5, 21.0
    outer = (cq.Workplane("YZ").workplane(offset=x0).center(0, w.AZ).circle(10.2)
             .workplane(offset=x1 - x0).circle(8.2).loft())
    inner = cq.Workplane("YZ").workplane(offset=x0 - 1).center(0, w.AZ).circle(6.6).extrude(x1 - x0 + 2)
    b = outer.cut(inner).intersect(w.box(x0 - 1, x1 + 1, -20, 20, w.AZ - 0.5, 60))
    try:
        c = b.faces(">X").edges().chamfer(0.6)
        if c.val().isValid():
            b = c
    except Exception:
        pass
    return b


def haube(lift=0.0):
    h = _haube_mk1(0).union(blende())
    if lift:
        h = h.translate((0, 0, lift))
    return h


w.zunge = zunge
w.haube = haube
