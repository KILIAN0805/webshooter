import sys, math; sys.path.insert(0,'/home/claude')
import webshooter_mk3 as w, cadquery as cq
def vol(a,b):
    try:
        i=a.intersect(b); return sum(s.Volume() for s in i.solids().vals())
    except Exception as e: return -1
H=w.halterung(); S=w.schieber(); U=w.unterschale(); HB=w.haube(); K=w.flasche_kopf(); B=w.flasche_koerper()
def stifte(angle=0):
    out=[]
    for s in (1,-1):
        y0,y1=w.sym(12.5-0.0, w.CH1, s)
        out.append(w.ycyl(w.D_PIN/2,y0,y1,w.PIV_X,w.PIV_Z))
        y0,y1=w.sym(w.LK0, w.CH1, s)
        c=w.ycyl(w.D_PIN/2,y0,y1,w.PIV_X,w.LINK_Z)
        if angle: c=c.rotate((w.PIV_X,0,w.PIV_Z),(w.PIV_X,1,w.PIV_Z),angle)
        out.append(c)
    r=out[0]
    for o in out[1:]: r=r.union(o)
    return r
print("Ruhe:")
A=w.abzug(0); P=stifte(0)
pairs=dict(H=H,S=S,A=A,HB=HB,U=U,K=K,B=B)
names=list(pairs)
for i in range(len(names)):
    for j in range(i+1,len(names)):
        v=vol(pairs[names[i]],pairs[names[j]])
        if v>0.01: print("  ",names[i],names[j],round(v,3))
for n in names:
    v=vol(P,pairs[n]); print("   Stifte vs",n,round(v,3))
print("Bewegung:")
for dx in (1,2,3,4.0,4.6):
    ang=math.degrees(math.asin(dx/w.ARM_S))
    A=w.abzug(ang); Sx=S.translate((dx,0,0)); Bx=B.translate((min(dx,w.STROKE),0,0)); P=stifte(ang)
    res=[]
    for n,o in dict(H=H,HB=HB,U=U,K=K).items():
        for m,q in dict(A=A,S=Sx,B=Bx).items():
            v=vol(o,q)
            if v>0.01: res.append(f"{m}-{n}:{v:.2f}")
    for m,q in dict(A=A,S=Sx).items():
        pass
    v=vol(A,Sx); 
    if v>0.01: res.append(f"A-S:{v:.2f}")
    v=vol(Sx,Bx)
    if v>0.01: res.append(f"S-B:{v:.2f}")
    print(f"  dx {dx} Winkel {ang:.1f}", res or "frei")
