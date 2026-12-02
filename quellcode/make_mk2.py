import sys, os, json, shutil; sys.path.insert(0,__import__("os").path.dirname(__file__))
import ws_mk2, webshooter_mk1 as w, cadquery as cq
from export_mk1 import pack
R="/home/claude/webshooter"
pack("schrauben",f"{R}/modelle/webshooter-mk2-mit-schrauben.json")
pack("stifte",f"{R}/modelle/webshooter-mk2-ohne-schrauben.json")
# Dateien fuer den Chat
out="/home/claude/outmk2s"; shutil.rmtree(out,ignore_errors=True); os.makedirs(out)
for n,p in w.parts().items():
    cq.exporters.export(p,f"{out}/{n}.stl",tolerance=0.05,angularTolerance=0.1)
print("ok")
