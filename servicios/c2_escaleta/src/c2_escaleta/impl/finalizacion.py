"""Tarea diaria de C2 (RN-C2-07): los eventos `published` cuyo end_date ya ha pasado pasan a `finished`.

No es una operacion de la API. Publica EV-15 EventoModificado por cada evento que finaliza, en la misma
transaccion que el cambio. Hay que llamarla una vez al dia (por ejemplo desde un planificador).
"""
from datetime import date

from ..dao.factory import get_factory
from .comun import ErrorApi
from .eventos import evento_de_cambio


def finalizar_eventos_vencidos(hoy=None):
    """Devuelve los event_id que ha finalizado. `hoy` solo se pasa en las pruebas."""
    hoy = hoy or date.today()
    dao = get_factory().getEventDAO()
    finalizados = []
    for event in dao.get_events():
        if event.status.value != "published" or (event.end_date or event.var_date) >= hoy:
            continue

        def preparar(actual):
            if actual.status.value != "published":           # otro proceso se ha adelantado
                raise ErrorApi.conflicto("El evento ya no está publicado.")
            return {"status": "finished"}
        try:
            dao.update_event(event.event_id, preparar, evento_de_cambio)
            finalizados.append(event.event_id)
        except ErrorApi:
            continue
    return finalizados
