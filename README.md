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
