"""
Documento guardado -> modelo de la API. Lo usan los DAO de memoria y de Firebase.

Los eventos de PI guardan la fecha como texto, "" en vez de null y no tienen los campos nuevos
(status, end_date, version) hasta que los anade migrar_firebase.py: se arregla al leer.
"""
from datetime import date, datetime, timezone

from ..models.event import Event
from ..models.slot import Slot

_ESTADOS_EVENTO = {"draft", "published", "finished"}
_ESTADOS_SLOT = {"scheduled", "confirmed", "cancelled"}
_SIN_FECHA = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _texto(valor):
    return str(valor) if valor not in (None, "") else None


def a_fecha_corta(valor):
    """'2026-07-24' (o una fecha-hora) -> date; None si no se entiende."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def a_fecha_hora(valor):
    if isinstance(valor, datetime):
        fecha = valor
    else:
        try:
            fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        except ValueError:
            return None
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def _numero(valor):
    try:
        return float(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def a_event(event_id, d):
    inicio = a_fecha_corta(d.get("date")) or date(1970, 1, 1)
    return Event(event_id=event_id, name=d.get("name") or "", date=inicio,
                 end_date=a_fecha_corta(d.get("end_date")) or inicio,
                 location=d.get("location") or "", description=_texto(d.get("description")),
                 image=_texto(d.get("image")), services=list(d.get("services") or []),
                 artists=list(d.get("artists") or []),
                 status=d.get("status") if d.get("status") in _ESTADOS_EVENTO else "published",
                 price=_numero(d.get("price")), version=d.get("version") or 1)


def a_slot(slot_id, d):
    return Slot(slot_id=slot_id, event_id=d.get("event_id") or "", stage_id=d.get("stage_id") or "",
                artist_id=d.get("artist_id") or "", artist_name=_texto(d.get("artist_name")),
                start=a_fecha_hora(d.get("start")) or _SIN_FECHA, end=a_fecha_hora(d.get("end")) or _SIN_FECHA,
                status=d.get("status") if d.get("status") in _ESTADOS_SLOT else "scheduled",
                version=d.get("version") or 1)


def doc_event(event):
    """Event -> dict para guardar (sin id ni version; la fecha se guarda como en PI: 'YYYY-MM-DD')."""
    return event.model_dump(mode="json", by_alias=True, exclude={"event_id", "version"})


def doc_slot(slot):
    return slot.model_dump(mode="json", exclude={"slot_id", "version"})
