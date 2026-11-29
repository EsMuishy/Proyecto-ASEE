"""
Eventos de dominio que publica C6. Los DAO los guardan en outbox_c6 en la misma transaccion que
el pedido o el ajuste de stock (ADR-13). El formato de `data` es el que espera C7
(PedidoRealizadoData y StockAgotadoData en c7-analitica.yaml).
"""
from .comun import evento_dominio


def pedido_realizado(order):
    """EV-13 PedidoRealizado. El agregado es el pedido, que nace con version 1 y no cambia."""
    return evento_dominio("C6", "PedidoRealizado", order.order_id, 1, {
        "order_id": order.order_id, "user_id": order.user_id, "merch_id": order.merch_id,
        "quantity": order.quantity, "price": order.price})


def stock_agotado(item, version):
    """EV-14 StockAgotado. aggregate_version es la version del producto tras el cambio (ADR-17)."""
    return evento_dominio("C6", "StockAgotado", item.merch_id, version, {"merch_id": item.merch_id})


def si_se_agota(item, version, stock_anterior):
    """[EV-14] solo cuando el stock pasa de tener unidades a 0; si ya estaba a 0, no se repite."""
    return [stock_agotado(item, version)] if item.stock == 0 and stock_anterior > 0 else []
