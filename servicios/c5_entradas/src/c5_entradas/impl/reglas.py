"""Reglas compartidas por las operaciones de C5."""
import hashlib
import hmac
import re
from datetime import datetime, timezone

from ..dao.factory import get_factory
from .comun import SECRETO, ErrorApi

VISIBLES = ("published", "finished")    # lo que ve quien no es admin (RN-C2-05)


def hoy():
    return datetime.now(timezone.utc).date()


def evento(event_id):
    """Datos del evento segun la replica event_refs, o None si todavia no ha llegado."""
    return get_factory().getEventRefDAO().get_event(event_id)


def comprobar_no_finalizado(event_id):
    if (evento(event_id) or {}).get("status") == "finished":
        raise ErrorApi.conflicto("El evento ha finalizado: sus abonos son de solo lectura.")


def codigo_qr(ticket_id):
    """Codigo de acceso de la entrada: su id firmado, para que no se pueda inventar uno valido."""
    firma = hmac.new(SECRETO, ticket_id.encode(), hashlib.sha256).hexdigest()[:16]
    return f"SUBSONIC-{ticket_id}-{firma}"


def orden_natural(texto):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", texto)]


def paginar(lista, limit, offset):
    inicio = offset or 0
    return lista[inicio:inicio + (limit or 50)]


def buscar_entrada(ticket_id, ctx):
    """La entrada, si existe y es del usuario (o el usuario es admin)."""
    ticket = get_factory().getTicketDAO().get_ticket(ticket_id)
    if ticket is None:
        raise ErrorApi.no_encontrado("No existe la entrada.")
    if ctx.role != "admin" and ticket.user_id != ctx.user_id:
        raise ErrorApi.prohibido("Solo el propietario de la entrada o un administrador pueden usarla.")
    return ticket
