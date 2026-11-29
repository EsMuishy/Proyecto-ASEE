"""
Llamadas de C7 a otros componentes (comunicacion sincrona de tipo consulta, I-12), solo para
GET /recommendations/artists/{artist_id}:

  - C7 -> C3  GET /artists/{artist_id}    genero del artista (404 si no existe)
  - C7 -> C3  GET /artists?genre=...      artistas activos del mismo genero
  - C7 -> C3  GET /artists?ids=...        nombre e imagen de los recomendados, en una sola llamada
  - C7 -> C2  GET /artists/{artist_id}/slots   actuaciones del artista (solo las activas)

Hay dos implementaciones de `Clientes` y la logica de negocio no sabe cual usa:
  - ClientesHttp (semana 3): llamadas reales con impl/llamadas.py. Es la que se usa al arrancar con
    servicios/arrancar.py (SUBSONIC_LLAMADAS=http).
  - ClientesSimulados: respuestas con los mismos datos de prueba que C3 y C2. La usan las pruebas y
    `arrancar.py c7 --simuladas`, para probar C7 sin arrancar C3 ni C2.

Si C3 o C2 no responden, el cliente lanza ErrorApi.servicio_no_disponible (503). La logica decide que
hacer: sin C3 no hay recomendaciones; sin C2 se degradan a las de genero.
"""
import os
from urllib.parse import quote

from . import llamadas
from .comun import ErrorApi


class Clientes:
    def artista(self, artist_id):
        """C3: {artist_id, name, musicgenre, image} o None si no existe o esta archivado."""
        raise NotImplementedError

    def artistas(self, genre=None, ids=None):
        """C3: lista de artistas activos, filtrada por genero y/o por ids."""
        raise NotImplementedError

    def actuaciones(self, artist_id):
        """C2: lista de {slot_id, event_id, artist_id, status} del artista, sin las canceladas."""
        raise NotImplementedError


def _artista(artist_id, name, genre):
    return {"artist_id": artist_id, "name": name, "musicgenre": genre,
            "image": f"https://picsum.photos/seed/{artist_id.split('_')[1]}/600/400", "status": "active"}


class ClientesSimulados(Clientes):
    """Respuestas de C3 y C2 simuladas con sus datos de prueba. Los atributos se pueden cambiar."""

    def __init__(self):
        self.artistas_c3 = {a["artist_id"]: a for a in [
            _artista("artist_nova", "Nova Pulse", "techno"), _artista("artist_lumen", "Lumen", "house"),
            _artista("artist_echo", "Echo Drift", "trance"), _artista("artist_vortex", "Vortex", "dnb"),
            _artista("artist_mirage", "Mirage", "progressive"), _artista("artist_solace", "Solace", "ambient")]}
        self.actuaciones_c2 = [
            {"slot_id": "slot_0001", "event_id": "event_brasil", "artist_id": "artist_lumen", "status": "confirmed"},
            {"slot_id": "slot_0002", "event_id": "event_brasil", "artist_id": "artist_echo", "status": "scheduled"},
            {"slot_id": "slot_0003", "event_id": "event_belgium", "artist_id": "artist_nova", "status": "confirmed"}]
        self.c3_disponible = True
        self.c2_disponible = True

    def _c3(self):
        if not self.c3_disponible:
            raise ErrorApi.servicio_no_disponible("C3 Catálogo no responde.")

    def artista(self, artist_id):
        self._c3()
        a = self.artistas_c3.get(artist_id)
        return dict(a) if a and a["status"] == "active" else None

    def artistas(self, genre=None, ids=None):
        self._c3()
        return [dict(a) for a in self.artistas_c3.values() if a["status"] == "active"
                and (genre is None or a["musicgenre"] == genre) and (ids is None or a["artist_id"] in ids)]

    def actuaciones(self, artist_id):
        if not self.c2_disponible:
            raise ErrorApi.servicio_no_disponible("C2 Escaleta no responde.")
        return [dict(s) for s in self.actuaciones_c2 if s["artist_id"] == artist_id and s["status"] != "cancelled"]


def _resumen(a):
    return {"artist_id": a["artist_id"], "name": a["name"], "musicgenre": a["musicgenre"],
            "image": a.get("image"), "status": a.get("status") or "active"}


class ClientesHttp(Clientes):
    """Llamadas reales. Si C3 o C2 no responden, llamadas.get lanza 503."""

    MAXIMO_IDS = 100                         # maxItems de ?ids= en c3-catalogo.yaml

    def artista(self, artist_id):
        a = llamadas.get("c3", f"/artists/{quote(artist_id, safe='')}")
        return _resumen(a) if a and (a.get("status") or "active") == "active" else None

    def artistas(self, genre=None, ids=None):
        if ids is None:
            params = {"limit": 100, **({"genre": genre} if genre else {})}
            return [_resumen(a) for a in llamadas.get("c3", "/artists", params) or []]
        resultado = []
        for i in range(0, len(ids), self.MAXIMO_IDS):         # una llamada por cada 100 ids
            params = {"ids": ",".join(ids[i:i + self.MAXIMO_IDS]), "limit": 100,
                      **({"genre": genre} if genre else {})}
            resultado += [_resumen(a) for a in llamadas.get("c3", "/artists", params) or []]
        return resultado

    def actuaciones(self, artist_id):
        slots = llamadas.get("c2", f"/artists/{quote(artist_id, safe='')}/slots", si_no_existe=[])
        return [{"slot_id": s["slot_id"], "event_id": s["event_id"], "artist_id": s["artist_id"],
                 "status": s["status"]} for s in slots if s["status"] != "cancelled"]


_clientes = None


def get_clientes():
    global _clientes
    if _clientes is None:
        http = os.environ.get("SUBSONIC_LLAMADAS", "simuladas").strip().lower() == "http"
        _clientes = ClientesHttp() if http else ClientesSimulados()
    return _clientes


def set_clientes(clientes):
    """Para las pruebas. None vuelve a elegirlos segun SUBSONIC_LLAMADAS (http o simuladas)."""
    global _clientes
    _clientes = clientes
