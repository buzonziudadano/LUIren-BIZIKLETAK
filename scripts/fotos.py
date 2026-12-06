"""Descarga las fotos adjuntas de los avisos (data/avisos.json) en fotos/<id>.jpg.
El buzón sirve los adjuntos dentro de una sesión: primero se abre el aviso y luego el adjunto."""
import http.cookiejar, json, time, urllib.request
from pathlib import Path

BASE = "https://www.vitoria-gasteiz.org/wb021/was/comentarioAction.do?idioma=es&accion=verAdjunto&claveComentario={}&archivoExtension=jpg&idBuzon=1"
HDR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/125 Safari/537.36", "Accept-Language": "es-ES,es;q=0.9"}
def reducir(p):  # web-erako: 1400 px gehienez, metadatu gabe
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((1400, 1400))
    im.save(p, "JPEG", quality=80, optimize=True, progressive=True)

OUT = Path("fotos"); OUT.mkdir(exist_ok=True)
avisos = json.load(open("data/avisos.json", encoding="utf-8"))
estado = {}
for a in avisos:
    for f in a["fotos"]:
        dest = OUT / f"{f}.jpg"
        if dest.exists() and dest.stat().st_size > 2000:
            estado[f] = "ok"; continue
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        try:
            op.open(urllib.request.Request(a["url"], headers=HDR), timeout=30).read()
            r = op.open(urllib.request.Request(BASE.format(f), headers={**HDR, "Referer": a["url"]}), timeout=60)
            data, tipo = r.read(), r.headers.get("Content-Type", "")
            if data[:3] == b"\xff\xd8\xff" or "image" in tipo:
                tmp = dest.with_suffix(".tmp")   # si la imagen viene rota no queda nada en fotos/ y se reintenta
                try: tmp.write_bytes(data); reducir(tmp); tmp.replace(dest); estado[f] = "ok"
                finally: tmp.unlink(missing_ok=True)
            else:
                estado[f] = f"no es imagen ({tipo}, {len(data)} bytes)"
        except Exception as e:
            estado[f] = f"error: {e}"
        time.sleep(0.5)
# miniaturas para la lista (fotos/txiki/<id>.jpg, 160 px)
from PIL import Image
MIN = OUT / "txiki"; MIN.mkdir(exist_ok=True)
for f in estado:
    src, dst = OUT / f"{f}.jpg", MIN / f"{f}.jpg"
    if estado[f] == "ok" and not dst.exists():
        im = Image.open(src); im.thumbnail((160, 160)); im.save(dst, "JPEG", quality=72, optimize=True)
Path("data/fotos.json").write_text(json.dumps(estado, indent=1, ensure_ascii=False), encoding="utf-8")
print(sum(v == "ok" for v in estado.values()), "de", len(estado), "fotos")
