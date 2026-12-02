import json, re
src = open("scripts/actualizar.py", encoding="utf-8").read()
cut = src.index("nuevos, sin_lugar, no_encontrados")
ns = {"__name__": "x"}; exec(src[:cut].replace('print("avisos nuevos:"', 'pass #'), ns)
urls = {
 "390076": "https://www.vitoria-gasteiz.org/wb021/was/comentarioAction.do?idioma=es&accion=verComentarios&claveAsuntoCom=390076&claveAsuntoGestorCom=827169&claveAreaCom=",
 "386785": "https://www.vitoria-gasteiz.org/wb021/was/comentarioAction.do?idioma=es&accion=verComentarios&claveAsuntoCom=386785&claveAsuntoGestorCom=822208&claveAreaCom=",
 "388642": "https://www.vitoria-gasteiz.org/wb021/was/comentarioAction.do?idioma=es&accion=verComentarios&claveAsuntoCom=388642&claveAsuntoGestorCom=825040&claveAreaCom=",
}
out = {}
for k, u in urls.items():
    t, f, a = ns["leer_hilo"](u)
    qs = ns["lugares"](t)
    out[k] = {"texto": t[:600], "fotos": f, "ayto": a[:200], "q": qs}
out["geo"] = {q: ns["geolocalizar"](q) for q in ["Portal de betoño 6", "Londres | Avenida 8 de Marzo", "Cantón de la Soledad | Zapatería", "Basoa", "Plaza de los Abogados de Oficio"]}
open("data/prueba.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
