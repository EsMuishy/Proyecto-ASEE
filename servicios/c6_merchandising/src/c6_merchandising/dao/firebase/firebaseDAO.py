# dao/firebase/firebaseDAO.py
"""
DAOs de C6 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  merch/{merch_id}            productos de PI (merch1...) + version
  merch_orders/{order_id}     pedidos de PI + total y version
  outbox_c6/{event_uuid}      EV-13 y EV-14 pendientes de publicar (ADR-13)

Los documentos de PI pueden no tener los campos nuevos, tener "" en vez de null o guardar la
fecha del pedido como "2026-09-10 12:05:00": a_merch() y a_order() lo arreglan al leer.
"""
from datetime import datetime, timezone

from ...models.merch_category import MerchCategory
from ...models.merch_item import MerchItem
from ...models.order import Order
from ..interfaceMerchDAO import InterfaceMerchDAO, StockInsuficiente
from ..interfaceOrderDAO import InterfaceOrderDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO

MERCH = "merch"
ORDERS = "merch_orders"
OUTBOX = "outbox_c6"

_CATEGORIAS = {c.value for c in MerchCategory}
_SIN_FECHA = datetime(1970, 1, 1, tzinfo=timezone.utc)


def a_merch(merch_id, d):
    """Documento de merch -> MerchItem."""
    categoria = d.get("category")
    return MerchItem(merch_id=merch_id, name=d.get("name") or "",
                     category=categoria if categoria in _CATEGORIAS else None,
                     price=float(d.get("price") or 0), stock=max(int(d.get("stock") or 0), 0),
                     description=d.get("description") or None, image=d.get("image") or None)


def a_fecha(valor):
    """Fecha del pedido como datetime con zona horaria (PI guardaba 'YYYY-MM-DD HH:MM:SS')."""
    if isinstance(valor, datetime):
        fecha = valor
    else:
        try:
            fecha = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        except ValueError:
            return _SIN_FECHA
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def a_order(order_id, d):
    """Documento de merch_orders -> Order."""
    price = float(d.get("price") or 0)
    quantity = max(int(d.get("quantity") or 1), 1)
    total = d.get("total")
    return Order(order_id=order_id, user_id=d.get("user_id") or "", merch_id=d.get("merch_id") or "",
                 merch_name=d.get("merch_name") or None, price=price, quantity=quantity,
                 total=float(total) if total is not None else round(price * quantity, 2),
                 purchase_date=a_fecha(d.get("purchase_date")))


def _descontar(conector, transaccion, merch_id, delta):
    """Lee el producto dentro de la transaccion y deja preparada la escritura del nuevo stock.
    Devuelve (MerchItem, version, stock_anterior), o None si no existe."""
    ref = conector.coleccion(MERCH).document(merch_id)
    doc = ref.get(transaction=transaccion)
    if not doc.exists:
        return None
    datos = doc.to_dict()
    anterior = int(datos.get("stock") or 0)
    if anterior + delta < 0:
        raise StockInsuficiente(anterior)
    nuevos = {"stock": anterior + delta, "version": (datos.get("version") or 1) + 1}
    transaccion.update(ref, nuevos)
    return a_merch(merch_id, {**datos, **nuevos}), nuevos["version"], anterior


def _guardar_eventos(conector, transaccion, eventos):
    for evento in eventos:
        transaccion.set(conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)


class FirebaseMerchDAO(InterfaceMerchDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, merch_id):
        return self.conector.coleccion(MERCH).document(merch_id)

    def get_all_merch(self):
        return [a_merch(doc.id, doc.to_dict()) for doc in self.conector.coleccion(MERCH).stream()]

    def get_merch(self, merch_id):
        doc = self._ref(merch_id).get()
        return a_merch(doc.id, doc.to_dict()) if doc.exists else None

    def create_merch(self, item):
        self._ref(item.merch_id).create({**item.model_dump(mode="json"), "version": 1})

    def update_merch(self, merch_id, cambios):
        def cambio(transaccion):
            ref = self._ref(merch_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            nuevos = {**cambios, "version": (datos.get("version") or 1) + 1}
            transaccion.update(ref, nuevos)
            return a_merch(merch_id, {**datos, **nuevos})
        return self.conector.transaccion(cambio)

    def delete_merch(self, merch_id):
        ref = self._ref(merch_id)
        if not ref.get().exists:
            return False
        ref.delete()
        return True

    def adjust_stock(self, merch_id, delta, eventos):
        def cambio(transaccion):
            resultado = _descontar(self.conector, transaccion, merch_id, delta)
            if resultado is None:
                return None
            item, version, anterior = resultado
            _guardar_eventos(self.conector, transaccion, eventos(item, version, anterior))
            return item
        return self.conector.transaccion(cambio)


class FirebaseOrderDAO(InterfaceOrderDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_orders(self, user_id=None, merch_id=None):
        consulta = self.conector.coleccion(ORDERS)
        if user_id is not None:
            consulta = consulta.where("user_id", "==", user_id)
        if merch_id is not None:
            consulta = consulta.where("merch_id", "==", merch_id)
        return [a_order(doc.id, doc.to_dict()) for doc in consulta.stream()]

    def get_order(self, order_id):
        doc = self.conector.coleccion(ORDERS).document(order_id).get()
        return a_order(doc.id, doc.to_dict()) if doc.exists else None

    def place_order(self, merch_id, quantity, preparar):
        def compra(transaccion):
            # En Firestore todas las lecturas van antes que las escrituras: _descontar lee primero.
            resultado = _descontar(self.conector, transaccion, merch_id, -quantity)
            if resultado is None:
                return None
            order, eventos = preparar(*resultado)
            ref = self.conector.coleccion(ORDERS).document(order.order_id)
            transaccion.set(ref, {**order.model_dump(mode="json"), "version": 1})
            _guardar_eventos(self.conector, transaccion, eventos)
            return order
        return self.conector.transaccion(compra)


class FirebaseOutboxDAO(InterfaceOutboxDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_events(self):
        eventos = [doc.to_dict() for doc in self.conector.coleccion(OUTBOX).stream()]
        return sorted(eventos, key=lambda e: e["occurred_at"])

    def get_pending(self):
        # Firestore no permite buscar "sin el campo published_at": se filtra aqui (el outbox es pequeño).
        return [e for e in self.get_events() if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        self.conector.coleccion(OUTBOX).document(event_uuid).update({"published_at": published_at})
