# LUIren bizikletak

Mapa de los avisos de **L.U.I.** en el Buzón Ciudadano de Vitoria-Gasteiz sobre bicicletas
abandonadas: un punto por cada portal, esquina o plaza que nombra, con las fotos que adjunta.

- `data/direcciones.txt`: ubicaciones sacadas de los avisos.
- `scripts/descargar.py` + la Action *Descargar datos OSM y geocodificar*: baja portales y calles
  de OpenStreetMap y consulta Nominatim; deja los resultados en `data/osm/`.
- `index.html`: el mapa, con las coordenadas ya incluidas.

Datos de mapa © colaboradores de OpenStreetMap (ODbL).

`scripts/coordenadas.py` convierte cada dirección en coordenadas (`data/coordenadas.json`): portal exacto
cuando existe en OSM, cruce de calles para las esquinas y punto medio de la calle cuando solo se nombra la calle.

## Actualización semanal

Cada **martes** (16:13 UTC) la Action *Actualizar avisos, fotos y web*:
1. `scripts/actualizar.py` lee los avisos que recoge [buzon-irrati](https://github.com/BRRK-1312/buzon-irrati),
   coge los nuevos de L.U.I. sobre bicis, saca del texto calles/portales/esquinas y las geolocaliza con Nominatim.
2. `scripts/fotos.py` descarga sus fotos (1400 px, sin metadatos).
3. Publica en la rama `gh-pages` → https://buzonziudadano.github.io/LUIren-BIZIKLETAK/

`data/novedades.json` resume la última actualización: avisos añadidos, avisos sin ubicación y direcciones
que no se han encontrado (para corregirlas a mano en `data/coordenadas.json`).
También se puede lanzar a mano: Actions → *Actualizar avisos, fotos y web* → Run workflow.
