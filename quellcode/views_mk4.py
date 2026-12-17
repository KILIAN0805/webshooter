import sys; sys.path.insert(0,'/home/claude')
import numpy as np, webshooter_mk4 as w, raster
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
P=w.parts()
parts=([("Unterschale",P["6_Unterschale"],"#5a5e66")] if "6_Unterschale" in P else [])+[("Oberschale",P["1_Oberschale_Halterung"],"#3a3d44"),
       ("Schieber",P["2_Schieber_mit_Armen"],"#a9afb8"),("Flasche",w.flasche(),"#9cc3ec"),("Abzug",P["3_Abzug"],"#f0702a"),
       ("Rest",w.flasche_kopf(),"#9cc3ec")]
M=[]
for n,p,c in parts:
    m=raster.mesh_of(p,0.15,0.3); M.append((n,m,c))
allv=np.vstack([m.vertices for _,m,_ in M]); lo,hi=allv.min(0),allv.max(0)
# (Titel, u-Achse, v-Achse, Tiefe, u-Vorzeichen, v-Vorzeichen, Tiefen-Vorzeichen)
V=[("Von oben",0,1,2,1,1,1),("Von unten (Armseite)",0,1,2,1,-1,-1),
   ("Von der Daumenseite",0,2,1,1,1,1),("Von der Kleinfingerseite",0,2,1,-1,1,-1),
   ("Von vorne (Hand)",1,2,0,-1,1,1),("Von hinten (Ellbogen)",1,2,0,1,1,-1)]
AX="XYZ"; NM={0:"Länge",1:"Breite",2:"Höhe"}
fig,axs=plt.subplots(3,2,figsize=(16,19))
for ax,(t,u,v,d,su,sv,sd) in zip(axs.flat,V):
    polys=[];cols=[];depth=[]
    for n,m,c in M:
        T=m.vertices[m.faces]; nrm=m.face_normals
        keep=(nrm[:,d]*sd)>0.05
        T=T[keep]
        polys.append(np.stack([T[:,:,u]*su,T[:,:,v]*sv],-1)); depth.append(T[:,:,d].mean(1)*sd)
        sh=0.55+0.45*np.clip(nrm[keep][:,d]*sd,0,1)
        base=np.array(matplotlib.colors.to_rgb(c)); cols.append(np.clip(base[None,:]*sh[:,None],0,1))
    Pp=np.concatenate(polys); C=np.concatenate(cols); D=np.concatenate(depth); o=np.argsort(D)
    ax.add_collection(PolyCollection(Pp[o],facecolors=C[o],edgecolors=C[o],linewidths=0.2))
    u0,u1=sorted((lo[u]*su,hi[u]*su)); v0,v1=sorted((lo[v]*sv,hi[v]*sv))
    pad=14
    ax.set_xlim(u0-pad,u1+pad); ax.set_ylim(v0-pad-8,v1+pad); ax.set_aspect('equal')
    ax.set_xticks(np.arange(np.floor(u0/10)*10,u1+10,10)); ax.set_yticks(np.arange(np.floor(v0/10)*10,v1+10,10))
    ax.grid(True,lw=0.3,alpha=0.5); ax.tick_params(labelsize=7)
    ax.set_title(t,fontsize=14,loc='left')
    ax.annotate('',(u0,v0-pad*0.6),(u1,v0-pad*0.6),arrowprops=dict(arrowstyle='<->',lw=1))
    ax.text((u0+u1)/2,v0-pad*0.6-1,f"{NM[u]} {u1-u0:.0f} mm",ha='center',va='top',fontsize=11)
    ax.annotate('',(u1+pad*0.6,v0),(u1+pad*0.6,v1),arrowprops=dict(arrowstyle='<->',lw=1))
    ax.text(u1+pad*0.6+1.5,(v0+v1)/2,f"{NM[v]}\n{v1-v0:.0f} mm",va='center',fontsize=11)
fig.suptitle(("Webshooter MK4 Gummiband" if w.CLOSURE=="gummi" else "Webshooter MK4")+", Raster 10 mm",fontsize=18,x=0.02,ha='left')
plt.tight_layout(rect=(0,0,1,0.97)); plt.savefig('/home/claude/MK4_Gummiband_Ansichten.png' if w.CLOSURE=='gummi' else '/home/claude/MK4_Ansichten.png',dpi=110)
print(lo.round(1),hi.round(1))
