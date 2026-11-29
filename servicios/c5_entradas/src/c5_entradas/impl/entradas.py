"""Logica de negocio de las entradas de C5 (tag Entradas de c5-entradas.yaml)."""
import io
import random
import uuid
from datetime import datetime, timezone

import segno
from fastapi import Response

from ..apis.entradas_api_base import BaseEntradasApi
from ..dao.factory import get_factory
from ..models.ticket import Ticket
from .comun import ErrorApi, requerir_rol
from .eventos import entrada_vendida
from .reglas import buscar_entrada, codigo_qr, evento, hoy


class Entradas(BaseEntradasApi):

    async def buy_ticket(self, ticket_purchase):
        """I-09. Solo clientes (RN-C5-01). El evento tiene que estar published y no haber empezado
        segun event_refs (RN-C5-06). La venta es una transaccion sobre UN fragmento elegido al azar;
        si se llena entre medias se prueba otro (RN-C5-05, ADR-18)."""
        ctx = requerir_rol("client")
        abonos = get_factory().getPassDAO()
        model_pass = abonos.get_pass(ticket_purchase.pass_id)
        if model_pass is None:
            raise ErrorApi.no_encontrado("El abono no existe.")
        ref = evento(model_pass.event_id)
        if ref is None:
            raise ErrorApi.conflicto("El evento todavía no está en la réplica event_refs. "
                                     "Reinténtalo en unos segundos.")
        if ref.get("status") != "published":
            raise ErrorApi.conflicto("El evento no está publicado (RN-C5-06).")
        fecha_evento = str(ref.get("date") or "")[:10]
        if fecha_evento and fecha_evento <= hoy().isoformat():
            raise ErrorApi.conflicto("El evento ya ha empezado: no se venden más entradas (RN-C5-06).")

        def preparar(shard_id):
            ticket_id = f"tk_{uuid.uuid4().hex[:8]}"
            ticket = Ticket(ticket_id=ticket_id, user_id=ctx.user_id, event_id=model_pass.event_id,
                            pass_id=model_pass.pass_id, event_name=ref.get("name"), pass_name=model_pass.name,
                            event_date=fecha_evento, price=model_pass.price,      # RN-C5-02 y RN-C5-07
                            purchase_date=datetime.now(timezone.utc), status="active",
                            qr_code=codigo_qr(ticket_id), shard_id=shard_id)
            return ticket, [entrada_vendida(ticket)]

        shards = abonos.get_shards(model_pass.pass_id)
        con_plazas = [sid for sid, s in shards.items() if int(s.get("sold") or 0) < int(s.get("quota") or 0)]
        random.shuffle(con_plazas)
        tickets = get_factory().getTicketDAO()
        for shard_id in con_plazas:
            ticket = tickets.buy_in_shard(model_pass.pass_id, shard_id, preparar)
            if ticket is not None:
                return ticket
        raise ErrorApi.conflicto("Abono agotado (RN-C5-05).")

    async def list_my_tickets(self, status):
        ctx = requerir_rol("client")
        estado = status.value if status else None
        entradas = get_factory().getTicketDAO().get_tickets(user_id=ctx.user_id, status=estado)
        return sorted(entradas, key=lambda t: t.purchase_date, reverse=True)

    async def get_ticket(self, ticket_id):
        return buscar_entrada(ticket_id, requerir_rol("client", "admin"))

    async def get_ticket_qr(self, ticket_id):
        ticket = buscar_entrada(ticket_id, requerir_rol("client"))
        if ticket.status.value != "active":
            mensaje = "La entrada está cancelada." if ticket.status.value == "cancelled" else \
                "La entrada tiene una cancelación pendiente."
            raise ErrorApi.conflicto(mensaje)
        imagen = io.BytesIO()
        segno.make(ticket.qr_code or codigo_qr(ticket.ticket_id), error="m").save(imagen, kind="png", scale=8, border=2)
        return Response(content=imagen.getvalue(), media_type="image/png")
