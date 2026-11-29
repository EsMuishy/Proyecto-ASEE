from ....dao.interfaceMerchDAO import InterfaceMerchDAO
from ....dto.merchDTO import MerchDTO, MerchsDTO
from ....dto.merchOrderDTO import MerchOrderDTO, MerchOrdersDTO
from datetime import datetime
import json


class FirebaseMerchDAO(InterfaceMerchDAO):

    def __init__(self, collection, orders_collection):
        self.collection = collection
        self.orders_collection = orders_collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        m = MerchDTO()
        m.set_id(doc.id)
        m.set_name(d.get("name", ""))
        m.set_price(d.get("price", 0.0))
        m.set_image(d.get("image", ""))
        m.set_description(d.get("description", ""))
        m.set_category(d.get("category", ""))
        m.set_stock(d.get("stock", 0))
        return m

    def get_merch(self):
        merchs = MerchsDTO()
        try:
            for doc in self.collection.stream():
                merchs.insertMerch(self._doc_to_dto(doc).merchdto_to_dict())
        except Exception as e:
            print(e)
        return merchs.merchlist_to_json()

    def get_merch_item(self, merch_id):
        m = MerchDTO()
        try:
            doc = self.collection.document(merch_id).get()
            if doc.exists:
                m = self._doc_to_dto(doc)
        except Exception as e:
            print(e)
        return json.dumps(m.merchdto_to_dict())

    def buy_merch(self, order_dto):
        try:
            data = order_dto.merchorderdto_to_dict()
            data.pop("id", None)
            data["purchase_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ref = self.orders_collection.document()
            ref.set(data)
            return ref.id
        except Exception as e:
            print(e)
            return None

    def _order_to_dict(self, doc):
        d = doc.to_dict()
        o = MerchOrderDTO()
        o.set_id(doc.id)
        o.set_user_id(d.get("user_id", ""))
        o.set_merch_id(d.get("merch_id", ""))
        o.set_merch_name(d.get("merch_name", ""))
        o.set_price(d.get("price", 0.0))
        o.set_quantity(d.get("quantity", 1))
        o.set_purchase_date(d.get("purchase_date", ""))
        return o.merchorderdto_to_dict()

    def get_orders_by_user(self, user_id):
        """Solo las compras de merch de ese usuario (privacidad)."""
        orders = MerchOrdersDTO()
        try:
            query = self.orders_collection.where("user_id", "==", user_id).stream()
            for doc in query:
                orders.insertOrder(self._order_to_dict(doc))
        except Exception as e:
            print(e)
        return orders.orderlist_to_json()

    def get_all_orders(self):
        """Todos los pedidos de merch (para las estadisticas del admin)."""
        orders = MerchOrdersDTO()
        try:
            for doc in self.orders_collection.stream():
                orders.insertOrder(self._order_to_dict(doc))
        except Exception as e:
            print(e)
        return orders.orderlist_to_json()
