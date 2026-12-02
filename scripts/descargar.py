"""Descarga de OpenStreetMap los portales y calles de Vitoria-Gasteiz y
geocodifica con Nominatim la lista data/direcciones.txt. Solo librería estándar."""
import json, time, urllib.parse, urllib.request
from pathlib import Path

OUT = Path("data/osm"); OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "LUIren-bizikletak/1.0 (github.com/buzonziudadano/LUIren-BIZIKLETAK)"}
BBOX = "42.815,-2.740,42.880,-2.620"  # sur,oeste,norte,este
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]

def overpass(q, nombre):
    for url in OVERPASS:
        for intento in range(3):
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
                with urllib.request.urlopen(req, timeout=300) as r:
                    (OUT / nombre).write_bytes(r.read()); print("ok", nombre); return
            except Exception as e:
                print("fallo", nombre, url, e); time.sleep(15)
    raise SystemExit(f"No se pudo descargar {nombre}")

overpass(f'[out:json][timeout:240];nwr["addr:housenumber"]({BBOX});out center tags;', "portales.json")
overpass(f'[out:json][timeout:240];way["highway"]["name"]({BBOX});out geom tags;', "calles.json")
overpass(f'[out:json][timeout:240];(nwr["place"="square"]({BBOX});nwr["tourism"="hotel"]({BBOX});'
         f'nwr["amenity"~"school|college|townhall"]({BBOX});nwr["office"="government"]({BBOX});'
         f'nwr["leisure"~"park|pitch"]["name"]({BBOX}););out center tags;', "lugares.json")

res = {}
for d in Path("data/direcciones.txt").read_text(encoding="utf-8").splitlines():
    d = d.strip()
    if not d: continue
    q = d.split("|")[0].split("(")[0].strip() + ", Vitoria-Gasteiz"
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "es", "viewbox": "-2.74,42.88,-2.62,42.815", "bounded": 1})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            res[d] = json.load(r)
    except Exception as e:
        res[d] = {"error": str(e)}
    time.sleep(1.2)
(OUT / "nominatim.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("nominatim", len(res))
