"""Logica de negocio de las cancelaciones de C5 (tag Cancelaciones de c5-entradas.yaml)."""
from datetime import datetime, timezone

from ..apis.cancelaciones_api_base import BaseCancelacionesApi
from ..dao.factory import get_factory
from .comun import ErrorApi, requerir_rol
from .eventos import cancelacion_solicitada, entrada_cancelada
from .reglas import buscar_entrada, hoy, paginar


class Cancelaciones(BaseCancelacionesApi):

    async def request_cancellation(self, ticket_id, request_cancellation_request):
        """RN-C5-03: solo el propietario, solo entradas active y solo antes de event_date (la copia
        guardada en la entrada, sin preguntar a C2). Publica EV-11."""
        ctx = requerir_rol("client")
        buscar_entrada(ticket_id, ctx)
        motivo = request_cancellation_request.reason if request_cancellation_request else None

        def preparar(ticket):
            if ticket.status.value != "active":
                raise ErrorApi.conflicto("La entrada no está activa.")
            if ticket.event_date <= hoy():
                raise ErrorApi.conflicto("El evento ya ha empezado: no se puede cancelar (RN-C5-03).")
            cambios = {"status": "cancellation_requested", "cancellation_reason": motivo or None,
                       "cancellation_requested_at": datetime.now(timezone.utc).isoformat()}
            return cambios, False, lambda t, version: [cancelacion_solicitada(t, version)]

        return get_factory().getTicketDAO().update_ticket(ticket_id, preparar)

    async def list_pending_cancellations(self, event_id, limit, offset):
        requerir_rol("admin")
        dao = get_factory().getTicketDAO()
        pendientes = dao.get_tickets(status="cancellation_requested")
        if event_id:
            pendientes = [t for t in pendientes if t.event_id == event_id]
        pendientes.sort(key=lambda t: dao.get_cancellation_requested_at(t.ticket_id))   # las mas antiguas primero
        return paginar(pendientes, limit, offset)

    async def resolve_cancellation(self, ticket_id, resolution):
        """RN-C5-04. Aprobar: cancelled + devolver la plaza al fragmento (shard_id) + EV-12, todo en
        una transaccion. Rechazar: vuelve a active."""
        ctx = requerir_rol("admin")

        def preparar(ticket):
            if ticket.status.value != "cancellation_requested":
                raise ErrorApi.conflicto("La entrada no tiene una cancelación pendiente.")
            cambios = {"status": "cancelled" if resolution.approve else "active",
                       "resolution_comment": resolution.comment or None, "resolved_by": ctx.user_id,
                       "resolved_at": datetime.now(timezone.utc).isoformat()}
            if resolution.approve:
                return cambios, True, lambda t, version: [entrada_cancelada(t, version)]
            return cambios, False, lambda t, version: []

        ticket = get_factory().getTicketDAO().update_ticket(ticket_id, preparar)
        if ticket is None:
            raise ErrorApi.no_encontrado("No existe la entrada.")
        return ticket
