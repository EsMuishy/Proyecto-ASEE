"""
Llamadas de C2 a otros componentes (comunicacion sincrona de tipo consulta).

  - C2 -> C4  GET /events/{event_id}/stages        (I-05) escenarios del evento
  - C2 -> C3  GET /artists/{artist_id}/validation  (I-06) el artista existe y esta activo

Hay dos implementaciones de `Clientes` y la logica de negocio no sabe cual usa:
  - ClientesHttp (semana 3): llamadas reales con impl/llamadas.py. Es la que se usa al arrancar con
    servicios/arrancar.py (SUBSONIC_LLAMADAS=http).
  - ClientesSimulados: respuestas con los mismos datos de prueba que C3 y C4. La usan las pruebas y
    `arrancar.py c2 --simuladas`, para probar C2 sin arrancar C3 ni C4.

Si C3 o C4 no responden, el cliente lanza ErrorApi.servicio_no_disponible (503) y la operacion no
guarda nada.
"""
import os
from urllib.parse import quote

from . import llamadas
from .comun import ErrorApi


class Clientes:
    def escenarios(self, event_id):
        """I-05: conjunto con los stage_id de los espacios de tipo escenario del evento (tambien de borradores)."""
        raise NotImplementedError

    def validar_artista(self, artist_id):
        """I-06: (existe_y_esta_activo, nombre o None)."""
        raise NotImplementedError


class ClientesSimulados(Clientes):
    """Respuestas de C3 y C4 simuladas con sus datos de prueba. Los atributos se pueden cambiar."""

    def __init__(self):
        # C4 (dao/memory/memory_store.py): escenarios por evento
        self.escenarios_c4 = {"event_belgium": {"stage_belgium_main"}, "event_brasil": {"stage_brasil_main"},
                              "event_madrid": {"stage_madrid_main"}}
        # C3 (dao/memory/memory_store.py): artist_id -> (nombre, activo)
        self.artistas_c3 = {"artist_nova": ("Nova Pulse", True), "artist_lumen": ("Lumen", True),
                            "artist_echo": ("Echo Drift", True), "artist_vortex": ("Vortex", True),
                            "artist_mirage": ("Mirage", True), "artist_solace": ("Solace", True)}
        self.c4_disponible = True
        self.c3_disponible = True

    def escenarios(self, event_id):
        if not self.c4_disponible:
            raise ErrorApi.servicio_no_disponible("C4 Espacios no responde.")
        return set(self.escenarios_c4.get(event_id, ()))

    def validar_artista(self, artist_id):
        if not self.c3_disponible:
            raise ErrorApi.servicio_no_disponible("C3 Catálogo no responde.")
        nombre, activo = self.artistas_c3.get(artist_id, (None, False))
        return (True, nombre) if activo else (False, None)


class ClientesHttp(Clientes):
    """Llamadas reales. Si C4 o C3 no responden, llamadas.get lanza 503."""

    def escenarios(self, event_id):
        espacios = llamadas.get("c4", f"/events/{quote(event_id, safe='')}/stages", si_no_existe=[])
        return {e["space_id"] for e in espacios}

    def validar_artista(self, artist_id):
        r = llamadas.get("c3", f"/artists/{quote(artist_id, safe='')}/validation", si_no_existe={})
        return (True, r.get("name")) if r.get("exists") else (False, None)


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
