import json


class MerchOrdersDTO:
    def __init__(self):
        self.orderlist = []

    def insertOrder(self, elem):
        self.orderlist.append(elem)

    def orderlist_to_json(self):
        return json.dumps(self.orderlist)


class MerchOrderDTO:
    """
    Compra de un producto de merchandising por parte de un cliente.
    """

    def __init__(self):
        self.id = None
        self.user_id = None
        self.merch_id = None
        self.merch_name = None
        self.price = None
        self.quantity = None
        self.purchase_date = None

    def is_Empty(self):
        return self.id is None and self.user_id is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_user_id(self):
        return self.user_id

    def set_user_id(self, user_id):
        self.user_id = user_id

    def get_merch_id(self):
        return self.merch_id

    def set_merch_id(self, merch_id):
        self.merch_id = merch_id

    def get_merch_name(self):
        return self.merch_name

    def set_merch_name(self, merch_name):
        self.merch_name = merch_name

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_quantity(self):
        return self.quantity

    def set_quantity(self, quantity):
        self.quantity = quantity

    def get_purchase_date(self):
        return self.purchase_date

    def set_purchase_date(self, purchase_date):
        self.purchase_date = purchase_date

    def merchorderdto_to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "merch_id": self.merch_id,
            "merch_name": self.merch_name,
            "price": self.price,
            "quantity": self.quantity,
            "purchase_date": str(self.purchase_date),
        }
