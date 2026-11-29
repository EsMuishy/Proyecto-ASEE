"""Reglas compartidas por las operaciones de C2: visibilidad (RN-C2-05), fechas (RN-C2-03) y solapes
(RN-C2-01 y RN-C2-02)."""
import re
import uuid
from datetime import datetime, time, timedelta, timezone

from ..dao.factory import get_factory
from .comun import ErrorApi, contexto

VISIBLES_EVENTO = ("published",)                 # lo que ve quien no es admin en /events (RN-C2-05)
VISIBLES_ESCALETA = ("published", "finished")    # lo que ve quien no es admin en actuaciones y escaleta


def es_admin():
    ctx = contexto()
    return ctx is not None and ctx.role == "admin"


def nuevo_id(prefijo, nombre=None):
    base = re.sub(r"[^a-z0-9]+", "_", (nombre or "").lower()).strip("_")
    return f"{prefijo}_{base}_{uuid.uuid4().hex[:4]}" if base else f"{prefijo}_{uuid.uuid4().hex[:8]}"


def paginar(lista, limit, offset):
    inicio = offset or 0
    return lista[inicio:inicio + (limit or 50)]


def evento_visible(event, visibles):
    return es_admin() or event.status.value in visibles


def evento_o_404(event_id, visibles=None):
    """Evento, o 404 si no existe o (si se indican `visibles`) quien llama no puede verlo (RN-C2-05)."""
    event = get_factory().getEventDAO().get_event(event_id)
    if event is None or (visibles is not None and not evento_visible(event, visibles)):
        raise ErrorApi.no_encontrado("No existe el evento.")
    return event


def a_utc(fecha):
    """Una fecha-hora sin zona horaria se toma como UTC."""
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def comprobar_fechas_evento(inicio, fin):
    if fin < inicio:
        raise ErrorApi.datos_no_validos("La fecha de fin no puede ser anterior a la de inicio.",
                                        {"campos": {"end_date": "Debe ser igual o posterior a date."}})


def comprobar_horario(event, start, end):
    """400 si end no es posterior a start o la actuacion queda fuera de las fechas del evento (RN-C2-03)."""
    if end <= start:
        raise ErrorApi.datos_no_validos("La hora de fin debe ser posterior a la de inicio.",
                                        {"campos": {"end": "Debe ser posterior a start."}})
    desde = datetime.combine(event.var_date, time.min, tzinfo=start.tzinfo)
    hasta = datetime.combine((event.end_date or event.var_date) + timedelta(days=1), time.min, tzinfo=end.tzinfo)
    if start < desde or end > hasta:
        raise ErrorApi.datos_no_validos("La actuación queda fuera de las fechas del evento.")


def _se_solapan(start, end, otro):
    return start < otro.end and otro.start < end        # que una acabe cuando empieza otra no es solape


def comprobar_solapes(start, end, en_escenario, del_artista):
    """409 si hay solape con otra actuacion no cancelada del mismo escenario (RN-C2-01) o del mismo
    artista (RN-C2-02). Los slots cancelados no ocupan escenario ni artista."""
    choques = sorted({s.slot_id for s in list(en_escenario) + list(del_artista)
                      if s.status.value != "cancelled" and _se_solapan(start, end, s)})
    if choques:
        raise ErrorApi.conflicto("Solape con otra actuación del mismo escenario o artista.", {"slots": choques})
