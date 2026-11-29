"""Logica de negocio de los pedidos de C6 (tag Pedidos de c6-merchandising.yaml)."""
import uuid
from datetime import datetime, timezone

from ..apis.pedidos_api_base import BasePedidosApi
from ..dao.factory import get_factory
from ..dao.interfaceMerchDAO import StockInsuficiente
from ..models.order import Order
from .comun import ErrorApi, requerir_rol
from .eventos import pedido_realizado, si_se_agota
from .productos import paginar


def recientes_primero(pedidos):
    return sorted(pedidos, key=lambda o: o.purchase_date, reverse=True)


class Pedidos(BasePedidosApi):

    async def create_order(self, order_create):
        """I-11. Solo clientes (RN-C6-03); quantity >= 1 ya lo comprueba el modelo (RN-C6-01).
        Pedido + stock + EV-13 (+ EV-14) en una sola transaccion (RN-C6-02)."""
        ctx = requerir_rol("client")
        cantidad = order_create.quantity

        def preparar(item, version, stock_anterior):
            order = Order(order_id=f"ord_{uuid.uuid4().hex[:8]}", user_id=ctx.user_id, merch_id=item.merch_id,
                          merch_name=item.name, price=item.price, quantity=cantidad,
                          total=round(item.price * cantidad, 2), purchase_date=datetime.now(timezone.utc))
            return order, [pedido_realizado(order), *si_se_agota(item, version, stock_anterior)]

        try:
            order = get_factory().getOrderDAO().place_order(order_create.merch_id, cantidad, preparar)
        except StockInsuficiente as e:
            raise ErrorApi.conflicto("Stock insuficiente.", {"stock": e.disponible})
        if order is None:
            raise ErrorApi.no_encontrado("El producto no existe.")
        return order

    async def get_order(self, order_id):
        ctx = requerir_rol("client", "admin")
        order = get_factory().getOrderDAO().get_order(order_id)
        if order is None:
            raise ErrorApi.no_encontrado("No existe el pedido.")
        if ctx.role != "admin" and order.user_id != ctx.user_id:
            raise ErrorApi.prohibido("Solo el propietario del pedido o un administrador pueden verlo.")
        return order

    async def list_my_orders(self):
        ctx = requerir_rol("client")
        return recientes_primero(get_factory().getOrderDAO().get_orders(user_id=ctx.user_id))

    async def list_orders(self, merch_id, limit, offset):
        requerir_rol("admin")
        pedidos = recientes_primero(get_factory().getOrderDAO().get_orders(merch_id=merch_id or None))
        return paginar(pedidos, limit, offset)
