"""Compra de entradas y pedidos de merchandising (tag Tienda de c8-gateway.yaml)."""
from ..apis.tienda_api_base import BaseTiendaApi
from .delegar import cuerpo_de, delegar, seguro
from .sesion import usuario


class Tienda(BaseTiendaApi):

    async def list_merch(self):
        return delegar("c6", "GET", "/merch")

    async def buy_ticket(self, ticket_purchase):
        ctx = usuario("client")                                # I-09
        return delegar("c5", "POST", "/tickets", ctx=ctx, cuerpo=cuerpo_de(ticket_purchase))

    async def request_cancellation(self, ticket_id):
        ctx = usuario("client")
        return delegar("c5", "POST", f"/tickets/{seguro(ticket_id)}/cancellation", ctx=ctx)

    async def create_order(self, order_create):
        ctx = usuario("client")                                # I-11
        return delegar("c6", "POST", "/orders", ctx=ctx, cuerpo=cuerpo_de(order_create))
