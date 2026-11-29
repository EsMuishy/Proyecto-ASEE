"""Eventos (tag Programacion de c8-gateway.yaml): I-03 listado y I-04 detalle compuesto."""
from ..apis.programacin_api_base import BaseProgramacinApi
from .comun import ErrorApi
from .delegar import delegar, respuesta, seguro, sin_nulos
from . import llamadas
from .sesion import usuario_opcional

MAX_IDS = 100                    # maxItems de ?ids= en C3


class Programacion(BaseProgramacinApi):

    async def list_events(self, name, date_from, date_to):
        ctx = usuario_opcional()
        return delegar("c2", "GET", "/events", ctx=ctx,
                       params=sin_nulos(name=name, date_from=date_from, date_to=date_to))

    async def get_event_detail(self, event_id):
        """I-04: C2 (evento) + C3 GET /artists?ids=... (una sola llamada) + C5 (abonos). Si falla alguno,
        503 y no se devuelve nada a medias."""
        ctx = usuario_opcional()
        estado, evento = llamadas.reenviar("c2", "GET", f"/events/{seguro(event_id)}", ctx=ctx)
        if estado != 200:
            return respuesta(estado, evento)               # 404 si no existe o no es visible
        ids = (evento.get("artists") or [])[:MAX_IDS]
        artistas = []
        if ids:
            estado, artistas = llamadas.reenviar("c3", "GET", "/artists", params={"ids": ",".join(ids), "limit": MAX_IDS})
            if estado != 200:
                raise ErrorApi.servicio_no_disponible(f"C3 Catálogo ha respondido {estado}.")
        estado, abonos = llamadas.reenviar("c5", "GET", f"/events/{seguro(event_id)}/passes", ctx=ctx)
        if estado != 200:
            raise ErrorApi.servicio_no_disponible(f"C5 Entradas ha respondido {estado}.")
        return {"event": evento, "artists": artistas, "passes": abonos}
