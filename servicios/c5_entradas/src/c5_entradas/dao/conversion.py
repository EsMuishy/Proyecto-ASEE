"""
Documento guardado -> modelo de la API. Lo usan los DAO de memoria y de Firebase.

Los abonos y entradas de PI pueden no tener los campos nuevos, tener "" en vez de null o guardar
la fecha de compra como "2026-09-01 18:30:00": se arregla al leer.
"""
from datetime import date, datetime, timezone

from ..models.model_pass import ModelPass
from ..models.ticket import Ticket

_SIN_FECHA = datetime(1970, 1, 1, tzinfo=timezone.utc)
_ESTADOS = {"active", "cancellation_requested", "cancelled"}


def a_pass(pass_id, d, shards):
    """shards: dict shard_id -> {"quota", "sold"}. Sin fragmentos (abono de PI sin migrar), todo
    el cupo cuenta como disponible."""
    quota = int(d.get("quota") or sum(int(s.get("quota") or 0) for s in shards.values()) or 1)
    if shards:
        disponibles = sum(max(int(s.get("quota") or 0) - int(s.get("sold") or 0), 0) for s in shards.values())
    else:
        disponibles = quota
    return ModelPass(pass_id=pass_id, event_id=d.get("event_id") or "", name=d.get("name") or "",
                     price=float(d.get("price") or 0), services=list(d.get("services") or []),
                     description=d.get("description") or None, quota=max(quota, 1), available=disponibles)


def a_fecha_hora(valor):
    if isinstance(valor, datetime):
        fecha = valor
    else:
        try:
            fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        except ValueError:
            return _SIN_FECHA
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def a_fecha(valor):
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return _SIN_FECHA.date()


def a_ticket(ticket_id, d):
    estado = d.get("status") if d.get("status") in _ESTADOS else "active"
    shard = d.get("shard_id")
    return Ticket(ticket_id=ticket_id, user_id=d.get("user_id") or "", event_id=d.get("event_id") or "",
                  pass_id=d.get("pass_id") or "", event_name=d.get("event_name") or None,
                  pass_name=d.get("pass_name") or None, event_date=a_fecha(d.get("event_date")),
                  price=float(d.get("price") or 0), purchase_date=a_fecha_hora(d.get("purchase_date")),
                  status=estado, qr_code=d.get("qr_code") or None,
                  shard_id=str(shard) if shard not in (None, "") else None)
