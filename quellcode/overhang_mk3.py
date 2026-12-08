import sys; sys.path.insert(0,'/home/claude')
import numpy as np, webshooter_mk3 as w, raster
import make_mk3 as m
UP={"halter":(1,0,0),"unter":(1,0,0),"schieber":(0,0,-1),"abzug":(0,0,1),"stift_a":(0,0,1),"stift_v":(0,0,1),"testteil":(0,0,1),"haube":(0,0,1)}
P={"halter":w.halterung(),"unter":w.unterschale(),"schieber":w.schieber(),"abzug":w.abzug(),"stift_a":m.ST_A,"stift_v":m.ST_V,"testteil":m.TT}
for n,p in P.items():
    me=raster.mesh_of(p,0.05,0.15); up=np.array(UP[n],float)
    h=me.vertices@up; h0=h.min()
    fn=me.face_normals; d=fn@up; fh=(me.vertices[me.faces]@up).mean(1)
    bad=(d<-0.72)&(fh>h0+0.3)
    a=me.area_faces[bad].sum()
    # groesste zusammenhaengende Stellen grob: Hoehe/Position
    pts=me.triangles_center[bad]
    print(f"{n:9s} Ueberhang>45°: {a:7.1f} mm²", ("Hoehen "+str(np.round(np.unique(np.round(fh[bad]-h0)),0)[:12])) if a>0 else "")
