"""Reglas compartidas por las operaciones de C4: visibilidad segun el estado del evento (RN-C4-06)."""
import re

from ..dao.factory import get_factory
from .comun import ErrorApi, contexto_opcional

VISIBLES = ("published", "finished")    # lo que ve quien no es admin (RN-C2-05)


def es_admin():
    ctx = contexto_opcional()
    return ctx is not None and ctx.role == "admin"


def estado_evento(event_id):
    """Estado del evento segun la replica event_refs, o None si todavia no ha llegado."""
    ref = get_factory().getEventRefDAO().get_event(event_id)
    return ref.get("status") if ref else None


def comprobar_no_finalizado(event_id):
    if estado_evento(event_id) == "finished":
        raise ErrorApi.conflicto("El evento ha finalizado: sus espacios son de solo lectura (RN-C4-06).")


def orden_natural(texto):
    """space2 antes que space10."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", texto)]


def paginar(lista, limit, offset):
    inicio = offset or 0
    return lista[inicio:inicio + (limit or 50)]
