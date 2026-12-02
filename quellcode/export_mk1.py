import sys, json, base64, os, numpy as np
sys.path.insert(0,__import__("os").path.dirname(__file__))
import webshooter_mk1 as w, raster, cadquery as cq

def screw(L, head=1.65, hr=2.85):
    s=w.ycyl(1.5,-L,0,0,0).union(w.ycyl(hr,0,head,0,0))
    try: s=s.faces(">Y").edges().fillet(0.9)
    except Exception: pass
    return s

def stift(L):
    """Gedruckter Steckstift: Schaft 3,0 mm (Presssitz in 2,8-mm-Loch), Kopf 5,7 x 1,6 mm,
    unten 0,25 mm abgeflacht, damit er liegend gedruckt werden kann."""
    s=w.ycyl(1.5,-L,0,0,0).union(w.ycyl(2.85,0,1.6,0,0))
    try: s=s.faces("<Y").edges().chamfer(0.4)
    except Exception: pass
    try: s=s.faces(">Y").edges().fillet(0.6)
    except Exception: pass
    return s.cut(w.box(-5,5,-L-1,3,-10,-1.25))

def body_only():
    f=w.xcyl(w.D_BOTTLE/2, w.X_BOT, w.X_BOT+w.L_BODY,0,w.AZ)
    f=f.union(w.xcyl(w.D_CAP/2, w.X_BOT+w.L_BODY, w.X_CAP,0,w.AZ))
    return f.union(w.xcyl(4, w.X_CAP, w.X_FL_BACK+0.2,0,w.AZ))
def head_only():
    f=w.box(w.X_FL_BACK,-3,-w.FL_W/2,w.FL_W/2,w.AZ-w.FL_H/2,w.AZ+w.FL_H/2).edges("|X").fillet(3)
    return f.union(w.xcyl(w.D_NOZZLE/2-0.3,-3,27,0,w.AZ))

def pack(variant, path):
    P=w.parts()
    a,b=w.hinge_axis(); d=b-a
    pin=cq.Workplane(obj=cq.Solid.makeCylinder(0.87,d.Length+6,a-d.normalized()*3,d.normalized()))
    meshes={"halter":P["1_Oberschale_Halterung"],"unter":P["6_Unterschale"],"haube":P["5_Haube"],
     "schieber":P["2_Schieber"],"abzug":P["3_Abzug"].translate((-w.PIV_X,0,-w.PIV_Z)),
     "lasche":w.lasche(),"fl_body":body_only(),"fl_head":head_only(),"pin":pin}
    if variant=="schrauben": meshes.update(screw8=screw(8),screw5=screw(5))
    else: meshes.update(stift8=stift(8),stift5=stift(5))
    out={"geo":{},"variant":variant}
    for k,wp in meshes.items():
        m=raster.mesh_of(wp,0.05,0.12).smooth_shaded
        q=np.round(m.vertices/0.005).astype(np.int16); n=np.round(m.vertex_normals*127).astype(np.int8)
        out["geo"][k]=dict(p=base64.b64encode(q.tobytes()).decode(),n=base64.b64encode(n.tobytes()).decode(),
                           i=base64.b64encode(m.faces.astype(np.uint32).tobytes()).decode())
    out["k"]=dict(PIV_X=w.PIV_X,PIV_Z=w.PIV_Z,LINK_Z=w.LINK_Z,ARM_S=w.ARM_S,X_PIN=w.X_PIN,LK0=w.LK0,LK1=w.LK1,
       CH1=w.CH1,STROKE=w.STROKE,LEER=w.LEER,HW=w.HW,AZ=w.AZ,hinge=[a.toTuple(),b.toTuple()],pin_len=round(d.Length+6))
    json.dump(out,open(path,"w")); print(variant, round(os.path.getsize(path)/1e6,2),"MB, Stift",round(d.Length+6),"mm")

if __name__=="__main__":
    os.makedirs("/home/claude/outmk1o",exist_ok=True)
    for L,n in ((8,"Steckstift_Achse_und_Lasche_hinten_4x_drucken"),(5,"Steckstift_Lasche_vorne_2x_drucken")):
        cq.exporters.export(stift(L).rotate((0,0,0),(1,0,0),0),f"/home/claude/outmk1o/{n}.stl",tolerance=0.02,angularTolerance=0.06)
    pack("schrauben","/home/claude/webshooter/modelle/webshooter-mk1-mit-schrauben.json")
    pack("stifte","/home/claude/webshooter/modelle/webshooter-mk1-ohne-schrauben.json")
