# dao/memory/memoryDAO.py
"""DAOs de C6 con datos en memoria. Devuelven los modelos generados (DTO)."""
from ...models.merch_item import MerchItem
from ...models.order import Order
from ..interfaceMerchDAO import InterfaceMerchDAO, StockInsuficiente
from ..interfaceOrderDAO import InterfaceOrderDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from . import memory_store as store


def _merch(datos):
    return MerchItem(**{k: v for k, v in datos.items() if k != "version"})


def _order(datos):
    return Order(**{k: v for k, v in datos.items() if k != "version"})


def _descontar(merch_id, delta):
    """Cambia el stock y la version. Comprueba ANTES de escribir, asi un 409 no deja nada a medias."""
    datos = store.MERCH[merch_id]
    anterior = datos["stock"]
    if anterior + delta < 0:
        raise StockInsuficiente(anterior)
    datos["stock"] = anterior + delta
    datos["version"] += 1
    return _merch(datos), datos["version"], anterior


class MemoryMerchDAO(InterfaceMerchDAO):

    def get_all_merch(self):
        return [_merch(m) for m in store.MERCH.values()]

    def get_merch(self, merch_id):
        datos = store.MERCH.get(merch_id)
        return _merch(datos) if datos else None

    def create_merch(self, item):
        store.MERCH[item.merch_id] = {**item.model_dump(mode="json"), "version": 1}

    def update_merch(self, merch_id, cambios):
        datos = store.MERCH.get(merch_id)
        if datos is None:
            return None
        datos.update(cambios)
        datos["version"] += 1
        return _merch(datos)

    def delete_merch(self, merch_id):
        return store.MERCH.pop(merch_id, None) is not None

    def adjust_stock(self, merch_id, delta, eventos):
        if merch_id not in store.MERCH:
            return None
        item, version, anterior = _descontar(merch_id, delta)
        store.OUTBOX.extend(eventos(item, version, anterior))
        return item


class MemoryOrderDAO(InterfaceOrderDAO):

    def get_orders(self, user_id=None, merch_id=None):
        return [_order(o) for o in store.ORDERS.values()
                if (user_id is None or o["user_id"] == user_id)
                and (merch_id is None or o["merch_id"] == merch_id)]

    def get_order(self, order_id):
        datos = store.ORDERS.get(order_id)
        return _order(datos) if datos else None

    def place_order(self, merch_id, quantity, preparar):
        if merch_id not in store.MERCH:
            return None
        item, version, anterior = _descontar(merch_id, -quantity)
        order, eventos = preparar(item, version, anterior)
        store.ORDERS[order.order_id] = {**order.model_dump(mode="json"), "version": 1}
        store.OUTBOX.extend(eventos)
        return order


class MemoryOutboxDAO(InterfaceOutboxDAO):

    def get_events(self):
        return list(store.OUTBOX)

    def get_pending(self):
        return [e for e in store.OUTBOX if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        for evento in store.OUTBOX:
            if evento["event_uuid"] == event_uuid:
                evento["published_at"] = published_at
