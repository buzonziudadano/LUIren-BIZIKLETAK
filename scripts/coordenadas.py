"""Calcula las coordenadas de data/direcciones.txt a partir de data/osm/ → data/coordenadas.json"""
import json, math, re
from pathlib import Path
D = Path("data")
P = json.load(open(D/"osm/portales.json"))["elements"]
C = json.load(open(D/"osm/calles.json"))["elements"]
L = json.load(open(D/"osm/lugares.json"))["elements"]
NOM = json.load(open(D/"osm/nominatim.json"))

def center(e): return (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])
portal = {}
for e in P:
    t = e["tags"]
    if t.get("addr:street"): portal.setdefault((t["addr:street"].lower(), t["addr:housenumber"].strip().lower()), center(e))
ways = {}
for e in C: ways.setdefault(e["tags"]["name"], []).append([(g["lat"], g["lon"]) for g in e["geometry"]])
def dist(a, b): return math.hypot(a[0]-b[0], (a[1]-b[1])*math.cos(math.radians(a[0])))
def calle(n):           # punto medio de la calle
    pts = [p for w in ways[n] for p in w]; pts.sort(); return pts[len(pts)//2]
def cruce(a, b):        # punto más cercano entre dos calles
    pa = [p for w in ways[a] for p in w]; pb = [p for w in ways[b] for p in w]
    x, y = min(((p, q) for p in pa for q in pb), key=lambda t: dist(*t))
    return ((x[0]+y[0])/2, (x[1]+y[1])/2)
def lugar(n): return next(center(e) for e in L + C if e["tags"].get("name") == n and ("lat" in e or "center" in e))
def por(n, num):
    k = (n.lower(), str(num))
    if k in portal: return portal[k]
    # sin ese portal en OSM: interpolamos entre los vecinos de la misma acera
    ns = sorted(int(h) for (s, h) in portal if s == n.lower() and h.isdigit() and int(h) % 2 == num % 2)
    lo = max((x for x in ns if x < num), default=None); hi = min((x for x in ns if x > num), default=None)
    if lo is None and hi is None: raise KeyError(k)
    a = portal[(n.lower(), str(lo if lo is not None else hi))]; b = portal[(n.lower(), str(hi if hi is not None else lo))]
    APROX.add((n, num)); return ((a[0]+b[0])/2, (a[1]+b[1])/2)
APROX = set()

ESP = {  # dirección → (coordenadas, precisión)
 "Avenida Gasteiz 84": (lambda: por("Gasteiz hiribidea", 84), "portal"),
 "Coronación": (lambda: calle("Andre Maria Zuriaren Koroatzearen kalea"), "calle"),
 "Bruno Villarreal 5": (lambda: por("Bruno Villarreal kalea", 5), "portal"),
 "Bruno Villarreal 5 | Beethoven": (lambda: cruce("Bruno Villarreal kalea", "Beethoven kalea"), "esquina"),
 "Adriano VI | Pintor Vera Fajardo": (lambda: cruce("Adriano VI.aren kalea", "Aurelio Vera-Fajardo margolariaren kalea"), "esquina"),
 "Cantón de San Roque | Herrería": (lambda: cruce("San Roke kantoia", "Aiztogile kalea"), "esquina"),
 "Cantón de la Soledad | Zapatería": (lambda: cruce("Bakardade kantoia", "Zapatari kalea"), "esquina"),
 "Magdalena | Vicente Goikoetxea": (lambda: cruce("Magdalena kalea", "Vicente Goikoetxea kalea"), "esquina"),
 "Londres | Avenida 8 de Marzo": (lambda: cruce("Londres hiribidea", "Martxoak 8 etorbidea"), "esquina"),
 "Beato Tomás de Zumárraga | Siervas de Jesús": (lambda: cruce("Tomas Zumarraga dohatsuaren kalea", "Jesusen Zerbitzarien Fundatzailearen kalea"), "esquina"),
 # plaza junto a los juzgados, entre Avenida Gasteiz y Lascaray (rebautizada en 2024)
 "Plaza de los Abogados de Oficio": (lambda: cruce("Gasteiz hiribidea", "Laskarai kalea"), "plaza"),
 "Lazkaray 2": (lambda: por("Laskarai kalea", 2), "portal"),
 "Plaza Pascual de Andagoya": (lambda: lugar("Pascual Andagoia plaza"), "plaza"),
 "Plaza Pascual de Andagoya 1": (lambda: lugar("Pascual Andagoia plaza"), "plaza"),
 "Plaza Pascual de Andagoya 3": (lambda: lugar("Pascual Andagoia plaza"), "plaza"),
 "Obispo ballester 7": (lambda: por("Ballester apezpikuaren kalea", 7), "portal"),
 "Reyes catolicos 25": (lambda: por("Errege-erregina katolikoen kalea", 25), "portal"),
 "Olaguíbel (Delegación de Hacienda)": (lambda: lugar("Delegación de Hacienda"), "edificio"),
 "Ramón y Cajal (frente al hotel General Álava)": (lambda: lugar("AC Hotel General Álava"), "edificio"),
 "Luis Heintz (colegio Marianistas)": (lambda: lugar("Santa Maria ikastetxea"), "edificio"),
 "Colegio San Prudencio": (lambda: por("San Prudentzio ikastetxeko kalea", 2), "portal"),
 "Bastiturri 1": (lambda: calle("Bastiturri kalea"), "calle"),
 "Tenerías": (lambda: calle("Larrugile kalea"), "calle"),
 "Basoa": (lambda: calle("Basoa kalea"), "calle"),
 "Simón de Anda": (lambda: calle("Simon de Anda kalea"), "calle"),
 "Venezuela": (lambda: calle("Venezuela kalea"), "calle"),
 "Ramón y Cajal": (lambda: calle("Santiago Ramon y Cajal kalea"), "calle"),
}
out, malas = {}, []
for d in (D/"direcciones.txt").read_text(encoding="utf-8").splitlines():
    try:
        if d in ESP:
            f, prec = ESP[d]; ll = f()
        else:
            r = NOM[d][0]; ll = (float(r["lat"]), float(r["lon"]))
            num = re.search(r"\d+", d.split("|")[0])
            hit = num and num.group() in [x.strip() for x in r["display_name"].split(",")[:2]]
            prec = "portal" if hit else ("esquina" if "|" in d else ("plaza" if d.lower().startswith("plaza") else "calle"))
            if num and not hit: malas.append(d)
        out[d] = {"lat": round(ll[0], 6), "lon": round(ll[1], 6), "precision": prec}
    except Exception as e:
        out[d] = None; malas.append(f"{d} ({type(e).__name__})")
(D/"coordenadas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("interpolados:", APROX); print(len(out), "ok:", sum(1 for v in out.values() if v)); print("revisar:", malas)
