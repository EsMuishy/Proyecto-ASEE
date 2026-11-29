"""
Documento guardado -> modelo de la API. Lo usan los DAO de memoria y de Firebase.

Los espacios de PI guardan "" en vez de null (rented_by, event_name...), pueden no tener los
campos nuevos y algun valor puede no encajar en los enum del YAML: se arregla al leer.
"""
from datetime import datetime, timezone

from ..models.rental import Rental
from ..models.space import Space
from ..models.space_type import SpaceType

_TIPOS = {t.value for t in SpaceType}
_ESTADOS = {"free", "requested", "rented"}
_SIN_FECHA = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _numero(valor):
    try:
        return float(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def a_space(space_id, d):
    tipo = str(d.get("space_type") or "").lower()
    capacidad = d.get("capacity")
    return Space(space_id=space_id, event_id=d.get("event_id") or "", event_name=d.get("event_name") or None,
                 space_type=tipo if tipo in _TIPOS else "entretenimiento",
                 location=d.get("location") or None, dimensions=d.get("dimensions") or None,
                 size=_numero(d.get("size")), capacity=int(capacidad) if capacidad not in (None, "") else None,
                 price=_numero(d.get("price")) or 0.0, included_services=list(d.get("included_services") or []),
                 status=d.get("status") if d.get("status") in _ESTADOS else "free",
                 rented_by=d.get("rented_by") or None)


def a_fecha(valor):
    if valor in (None, ""):
        return None
    if isinstance(valor, datetime):
        fecha = valor
    else:
        try:
            fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        except ValueError:
            return None
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def a_rental(rental_id, d):
    return Rental(rental_id=rental_id, space_id=d.get("space_id") or "", provider_id=d.get("provider_id") or "",
                  status=d.get("status") or "pending", requested_at=a_fecha(d.get("requested_at")) or _SIN_FECHA,
                  provider_comment=d.get("provider_comment") or None, resolved_at=a_fecha(d.get("resolved_at")),
                  comment=d.get("comment") or None, resolved_by=d.get("resolved_by") or None)


def a_documento(modelo):
    """Modelo -> dict para guardar. rented_by vacio se guarda como "" (igual que PI, RN-C4-04)."""
    datos = modelo.model_dump(mode="json")
    if "rented_by" in datos and datos["rented_by"] is None:
        datos["rented_by"] = ""
    return datos
