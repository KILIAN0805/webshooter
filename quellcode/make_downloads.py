import sys, os, json, math, zipfile, shutil
sys.path.insert(0,__import__("os").path.dirname(__file__))
import cadquery as cq, trimesh
import webshooter_mk1 as w
VER=sys.argv[1] if len(sys.argv)>1 else 'mk1'
if VER=='mk2':
    import ws_mk2
from export_mk1 import stift
REPO="/home/claude/webshooter"
P=w.parts()
PRINT=[("01_Oberschale_Halterung","Oberschale / Halterung",1,P["1_Oberschale_Halterung"]),
       ("02_Schieber","Schieber",1,P["2_Schieber"]),
       ("03_Abzug","Abzug (Zunge)",1,P["3_Abzug"]),
       ("04_Lasche","Lasche",2,P["4_Lasche_2x_drucken"]),
       ("05_Haube","Haube",1,P["5_Haube"]),
       ("06_Unterschale","Unterschale",1,P["6_Unterschale"])]
PINS=[("07_Steckstift_8mm","Steckstift 8 mm (Achse + Lasche hinten)",4,stift(8)),
      ("08_Steckstift_5mm","Steckstift 5 mm (Lasche vorne)",2,stift(5))]
def assembly(with_pins):
    asm=cq.Assembly()
    for k,n,c,p in PRINT:
        if k!="04_Lasche": asm.add(p,name=k)
    for i,s in enumerate((1,-1)): asm.add(w.lasche_at(0,s),name=f"04_Lasche_{i+1}")
    asm.add(w.flasche(),name="Flasche_nur_Ansicht")
    if with_pins:
        def place(sc,x,y,z,s):
            t=sc if s>0 else sc.rotate((0,0,0),(0,0,1),180); return t.translate((x,s*y,z))
        i=0
        for s in (1,-1):
            for sc,x,y,z in ((stift(8),w.PIV_X,w.CH1,w.PIV_Z),(stift(5),w.PIV_X,w.CH1,w.LINK_Z),(stift(8),w.X_PIN,w.LK1,w.LINK_Z)):
                i+=1; asm.add(place(sc,x,y,z,s),name=f"Steckstift_{i}")
    return asm
SHARED=f"{VER}-druckteile"
done=set()
def build(slug,title,parts,with_pins,hw):
    d=f"{REPO}/downloads/{slug}"; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    man={"titel":title,"teile":[],"hinweis":hw}
    zipfiles=[]
    for key,name,count,p in parts:
        shared=key[:2] in ("01","02","03","04","05","06")
        dd=f"{REPO}/downloads/{SHARED}" if shared else d
        rel=f"../{SHARED}/" if shared else ""
        os.makedirs(dd,exist_ok=True)
        man["teile"].append({"name":name,"anzahl":count,"dateien":{f:f"{rel}{key}.{f}" for f in ("stl","step","3mf","obj")}})
        zipfiles+= [(f"{dd}/{key}.{f}",f"{key}.{f}") for f in ("stl","step","3mf","obj")]
        if (dd,key) in done: continue
        done.add((dd,key))
        d0=d; d=dd
        stl=f"{d}/{key}.stl"; cq.exporters.export(p,stl,tolerance=0.05,angularTolerance=0.1)
        cq.exporters.export(p,f"{d}/{key}.step")
        m=trimesh.load(stl)
        m.export(f"{d}/{key}.obj"); m.export(f"{d}/{key}.3mf")
        d=d0
    assembly(with_pins).save(f"{d}/00_Zusammenbau.step")
    man["zusammenbau"]="00_Zusammenbau.step"
    z=f"{d}/{slug}_alle_Dateien.zip"
    with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED) as zf:
        zf.write(f"{d}/00_Zusammenbau.step","00_Zusammenbau.step")
        for src,arc in zipfiles: zf.write(src,arc)
        zf.writestr("LIESMICH.txt",title+"\n\n"+"\n".join(f"{t['anzahl']}x {t['name']}" for t in man["teile"])+"\n\n"+hw+"\n\nDateiformate: STL/3MF (Slicer), STEP (CAD, z.B. Shapr3D), OBJ.\nFlasche im Zusammenbau ist nur Platzhalter.\n")
    man["zip"]=os.path.basename(z)
    json.dump(man,open(f"{d}/dateien.json","w"),ensure_ascii=False,indent=1)
    tot=sum(os.path.getsize(f"{d}/{f}") for f in os.listdir(d))
    print(slug, len(os.listdir(d)),"Dateien", round(tot/1e6,1),"MB, zip",round(os.path.getsize(z)/1e6,1),"MB")
FIL="Scharnierstift: 1,75-mm-Filament, ca. 11 cm (109 mm), Enden leicht platt drücken."
shutil.rmtree(f"{REPO}/downloads/{SHARED}",ignore_errors=True)
V=VER.upper()
build(f"webshooter-{VER}-mit-schrauben",f"Webshooter {V} mit Schrauben",PRINT,False,
      "Dazu kaufen: 4x M3x8 und 2x M3x5, Linsenkopf (ISO 7380). "+FIL)
build(f"webshooter-{VER}-ohne-schrauben",f"Webshooter {V} ohne Schrauben",PRINT+PINS,True,
      "Keine Schrauben nötig, Steckstifte liegend auf der flachen Seite drucken. "+FIL)
