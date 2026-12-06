"""Actualización semanal: añade los avisos nuevos de L.U.I. sobre bicis.

1. Lee los avisos recogidos por buzon-irrati (repo público, data/AAAA-Wss.json).
2. Se queda con los de L.U.I. que hablan de bicis y aún no están en data/avisos.json.
3. Abre cada aviso: texto de L.U.I., fotos adjuntas y respuesta del Ayuntamiento.
4. Saca del texto las calles/portales/esquinas y las geolocaliza con Nominatim.
5. Guarda data/avisos.json, data/coordenadas.json y data/novedades.json.
Solo librería estándar.
"""
import html as htmlmod, http.cookiejar, json, math, os, re, time, unicodedata, urllib.parse, urllib.request
from datetime import date, timedelta
from pathlib import Path

D = Path("data")
FUENTE = "https://raw.githubusercontent.com/BRRK-1312/buzon-irrati/main/data/{}.json"
UA = {"User-Agent": "LUIren-bizikletak/1.0 (github.com/buzonziudadano/LUIren-BIZIKLETAK)"}
WEB = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125 Safari/537.36",
       "Accept-Language": "es-ES,es;q=0.9"}
VIEWBOX = "-2.74,42.88,-2.62,42.815"

def norm(s): return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower().strip()
def es_lui(a): return norm(a).replace(" ", "") == "l.u.i."
def get(url, headers=UA, opener=None):
    op = opener or urllib.request.build_opener()
    for i in range(3):
        try:
            with op.open(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == 2: raise
            time.sleep(5)
def limpiar(html):
    t = re.sub(r"<br\s*/?>|</p>|</li>", "\n", html)
    t = re.sub(r"<[^>]+>", " ", t)
    for a, b in [("&nbsp;", " "), ("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&lt;", "<"), ("&gt;", ">"),
                 ("&aacute;", "á"), ("&eacute;", "é"), ("&iacute;", "í"), ("&oacute;", "ó"), ("&uacute;", "ú"),
                 ("&ntilde;", "ñ"), ("&Ntilde;", "Ñ"), ("&ordm;", "º")]:
        t = t.replace(a, b)
    t = htmlmod.unescape(t).replace("•", " ")
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()
                     if l.strip() and l.strip().lower() != "ver archivo adjunto")

# ── 1-2. Avisos nuevos ────────────────────────────────────────────────────────
avisos = json.load(open(D/"avisos.json", encoding="utf-8"))
coords = json.load(open(D/"coordenadas.json", encoding="utf-8"))
conocidos = {a["id"] for a in avisos}
semanas = sorted({(date.today() - timedelta(days=d)).strftime("%G-W%V") for d in range(0, 22, 7)})
candidatos = {}
for s in semanas:
    try:
        for x in json.loads(get(FUENTE.format(s))):
            autores = [x.get("autor")] + [v.get("autor") for v in x.get("vecinos", [])]
            if any(es_lui(a) for a in autores) and re.search(r"bici", x.get("titulo", "") + " " + x.get("extracto", ""), re.I):
                aid = re.search(r"claveAsuntoCom=(\d+)", x.get("url", ""))
                if not aid: print("aviso sin id:", x.get("url")); continue
                aid = aid[1]
                if aid not in conocidos:
                    candidatos[aid] = x
    except Exception as e:
        print("sin datos de", s, e)
print("avisos nuevos:", len(candidatos))

# ── 3. Leer cada aviso ────────────────────────────────────────────────────────
def leer_hilo(url):
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    html = get(url, WEB, op).decode("utf-8", "replace")
    textos, fotos, ayto = [], [], ""
    for m in re.finditer(r'<li(?:\s+class="([^"]*)")?\s+id="CM\d+">([\s\S]*?)</li>', html):
        pie = re.search(r'<p class="pie">([\s\S]*?)</p>', m[2])
        autor = re.split(r"\d{2}/\d{2}/\d{4}|\b(?:ayer|hoy)\s+\d|hace\s", limpiar(pie[1]) if pie else "")[0].strip()
        cuerpo = limpiar(m[2].replace(pie[0], "") if pie else m[2])
        if "respuesta" in (m[1] or "") or autor == "El Ayuntamiento":
            ayto = cuerpo[:300]
        elif es_lui(autor):
            textos.append(cuerpo)
            fotos += re.findall(r"accion=verAdjunto&(?:amp;)?claveComentario=(\d+)", m[2])
    return "\n".join(textos), list(dict.fromkeys(fotos)), ayto

# ── 4. Ubicaciones del texto ──────────────────────────────────────────────────
TIPO = r"(?:calle|c/|avenida|avda\.?|plaza|portal|cant[oó]n|pasaje|paseo|travesía|camino)"
def expandir(calle, nums):
    ns = re.findall(r"\d+", nums)
    return [f"{calle} {n}" for n in ns] or [calle]
def lugares(texto):
    out = []
    t = re.sub(r"\((?:\s*esquina\s+(?:con\s+)?)([^)]*)\)", r" esquina \1", texto, flags=re.I)
    t = re.sub(r"\([^)]*\)", " ", t)
    for trozo in re.split(r"[\n;]|\.\s+|\s+-\s+", t):
        s = re.sub(r"(?i)\bn[º°o]\.?\s*|\bportal(?:es)?\s+(?=\d)", "", trozo)
        s = re.sub(r"(?i)^\W*(?:en\s+|frente\s+a\s+|y\s+)?(?:la\s+|el\s+)?(?:calle\s+|c/\s*)?", "", s)
        s = re.sub(r"\s*[:,]\s*(?=\d)", " ", s).strip(" .,:-")
        if not s or len(s) > 70: continue
        partes = re.split(r"(?i)\s+(?:esquina(?:\s+con)?|esq\.?|con|y\s+(?=calle|avenida|plaza))\s+", s, maxsplit=1)
        a = partes[0]; b = partes[1].strip() if len(partes) > 1 else ""
        a = a.split(":")[0] if not re.search(r":\s*\d", a) else a
        a = a.strip(" ,.:"); b = re.sub(r"(?i)^(?:la\s+|el\s+)?(?:calle\s+|c/\s*)", "", b).strip(" ,.:")
        tiene_num = re.search(r"\d", a)
        if not (tiene_num or b or re.search(rf"(?i){TIPO}|plaza", trozo)): continue
        m = re.match(r"^(.*?[a-záéíóúñ.])\s+(\d+(?:\s*(?:,|y|\s)\s*\d+)*)\s*(?:enfrente|bis)?$", a, re.I)
        if m and not b: out += expandir(m[1].strip(), m[2])
        elif m: out.append(f"{m[1].strip()} {re.findall(r'[0-9]+', m[2])[0]} | {b}")
        elif b: out.append(f"{a} | {b}")
        elif not re.search(r"\d", a) and len(a.split()) <= 6: out.append(a)
    return list(dict.fromkeys(x[0].upper() + x[1:] for x in out if len(x) > 2))

# ── 5. Coordenadas (Nominatim) ────────────────────────────────────────────────
def nominatim(q, poligono=False, limite=1):
    p = {"q": q + ", Vitoria-Gasteiz", "format": "jsonv2", "limit": limite, "countrycodes": "es",
         "viewbox": VIEWBOX, "bounded": 1}
    if poligono: p["polygon_geojson"] = 1
    time.sleep(1.2)
    return json.loads(get("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(p)))
CALLES = {}
if (D/"osm/calles.json").exists():   # geometría completa de las calles (descargada de OSM)
    for e in json.load(open(D/"osm/calles.json", encoding="utf-8"))["elements"]:
        CALLES.setdefault(e["tags"]["name"], []).extend((g["lat"], g["lon"]) for g in e.get("geometry", []))
def puntos_calle(nombre):
    res = [r for r in nominatim(nombre, True, 10) if r.get("category") == "highway"]
    if not res: return []
    nom = res[0]["name"]
    if nom in CALLES: return CALLES[nom]
    pts = []
    for r in res:
        if r["name"] != nom: continue
        g = r.get("geojson", {}); c = g.get("coordinates", [])
        pts += [(y, x) for x, y in (c if g.get("type") == "LineString" else [c] if g.get("type") == "Point" else [])]
    return pts
def dist(a, b): return math.hypot(a[0]-b[0], (a[1]-b[1])*math.cos(math.radians(a[0])))
PLAZA_ABOGADOS = "Plaza de los Abogados de Oficio"
def alias(q):
    # «Plaza de la abogacía de oficio con Lascaray», «abogados de oficio»…: no está en OSM, ya tiene punto propio
    n = norm(q)
    return PLAZA_ABOGADOS if "abog" in n and "oficio" in n else q
def geolocalizar(q):
    a, _, b = (x.strip() for x in q.partition("|"))
    num = re.search(r"\d+", a)
    if num:
        r = nominatim(a)
        if r and num.group() in [x.strip() for x in r[0]["display_name"].split(",")[:2]]:
            return {"lat": float(r[0]["lat"]), "lon": float(r[0]["lon"]), "precision": "portal"}
        a = re.sub(r"\s*\d+.*$", "", a)
    if b:
        pa, pb = puntos_calle(a), puntos_calle(re.sub(r"\s*\d+.*$", "", b))
        if pa and pb:
            x, y = min(((p, q2) for p in pa for q2 in pb), key=lambda t: dist(*t))
            if dist(x, y) < 0.0015:
                return {"lat": (x[0]+y[0])/2, "lon": (x[1]+y[1])/2, "precision": "esquina"}
    r = nominatim(a)
    if r:
        cat = r[0].get("category")
        prec = "calle" if cat == "highway" and not a.lower().startswith("plaza") else \
               "plaza" if a.lower().startswith("plaza") or r[0].get("type") == "square" else "edificio"
        return {"lat": float(r[0]["lat"]), "lon": float(r[0]["lon"]), "precision": prec}
    return None

nuevos, sin_lugar, no_encontrados = [], [], []
for aid, x in sorted(candidatos.items(), key=lambda kv: kv[1]["fecha"]):
    try:
        texto, fotos, ayto = leer_hilo(x["url"])
    except Exception as e:
        print("no se pudo leer", x["url"], e); continue
    texto = texto or x.get("extracto", "")
    qs = list(dict.fromkeys(alias(q) for q in lugares(texto)))
    try:
        for q in qs:
            if q not in coords:
                c = geolocalizar(q)
                if c: coords[q] = {"lat": round(c["lat"], 6), "lon": round(c["lon"], 6), "precision": c["precision"]}
                else: no_encontrados.append(q)
    except Exception as e:   # Nominatim caído o limitado: el aviso se queda para la próxima ejecución
        print("geolocalización fallida, se reintentará", x["url"], e); continue
    qs = [q for q in qs if q in coords]
    if not qs: sin_lugar.append(x["url"])
    corto = re.sub(r"\s+", " ", texto).strip()
    nuevos.append({"id": aid, "fecha": x["fecha"][:10], "titulo": x["titulo"], "tema": x.get("tema", ""),
                   "url": x["url"], "extracto": corto[:257] + "..." if len(corto) > 260 else corto,
                   "lugar": "; ".join(qs), "fotos": fotos, "ayto": ayto, "q": qs})
    print(x["fecha"][:10], x["titulo"], "→", qs, len(fotos), "foto(s)")

# ── 6. Repaso: el buzón muestra los adjuntos y la respuesta del Ayuntamiento horas o días
#    después del aviso, así que se vuelven a leer los recientes a los que les falta algo.
limite = (date.today() - timedelta(days=int(os.environ.get("REPASO_DIAS") or 14))).isoformat()
for a in avisos:
    if a["fecha"] < limite or (a["fotos"] and a["ayto"]): continue
    try:
        _, fotos, ayto = leer_hilo(a["url"])
    except Exception as e:
        print("repaso: no se pudo leer", a["url"], e); continue
    nuevas = [f for f in fotos if f not in a["fotos"]]
    if nuevas or (ayto and ayto != a["ayto"]):
        a["fotos"] += nuevas; a["ayto"] = ayto or a["ayto"]
        print("repaso:", a["id"], a["fecha"], "+", len(nuevas), "foto(s)", "· respuesta del Ayuntamiento" if ayto else "")
    time.sleep(0.5)

avisos = sorted(avisos + nuevos, key=lambda a: a["fecha"])
(D/"avisos.json").write_text(json.dumps(avisos, ensure_ascii=False, indent=1), encoding="utf-8")
(D/"coordenadas.json").write_text(json.dumps(coords, ensure_ascii=False, indent=1), encoding="utf-8")
(D/"direcciones.txt").write_text("\n".join(sorted(coords)), encoding="utf-8")
(D/"novedades.json").write_text(json.dumps({"fecha": date.today().isoformat(), "nuevos": [n["url"] for n in nuevos],
    "sin_ubicacion": sin_lugar, "direcciones_no_encontradas": no_encontrados}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(nuevos)} avisos añadidos · {len(no_encontrados)} direcciones sin encontrar")
