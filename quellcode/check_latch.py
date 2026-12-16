import sys,math;sys.path.insert(0,'/home/claude')
import webshooter_mk4 as w
def vol(a,b):
    i=a.intersect(b); return sum(s.Volume() for s in i.solids().vals())
H=w.halterung(); U=w.unterschale()
for xc in w.LATCH_X:
    Hb=w.hebel(xc); B=w.buegel(xc); B0=w.buegel(xc,preload=False)
    print(f"Verschluss x={xc}: geschlossen")
    print("  Hebel-Unterschale",round(vol(Hb,U),2)," Hebel-Oberschale",round(vol(Hb,H),2))
    print("  Buegel(ohne Vorspannung)-Oberschale",round(vol(B0,H),2)," Buegel-Unterschale",round(vol(B0,U),2)," Buegel-Hebel",round(vol(B0,Hb),2))
    print("  Vorspannung: Buegel in Nase",round(vol(B,H),2),"mm3 (gewollt)")
    for ang in (10,20,30,40,50):
        Ha=w.hebel(xc,ang)
        Q=w.LG_["Q"]; P=w.LP; a=math.radians(ang)
        dy=(Q[0]-P[0])*math.cos(a)-(Q[1]-P[1])*math.sin(a)+P[0]-Q[0]
        dz=(Q[0]-P[0])*math.sin(a)+(Q[1]-P[1])*math.cos(a)+P[1]-Q[1]
        Ba=B0.translate((0,dy,dz))
        print(f"  offen {ang} Grad: Hebel-Unterschale {vol(Ha,U):.2f}  Buegel(verschoben)-Unterschale {vol(Ba,U):.2f}")
