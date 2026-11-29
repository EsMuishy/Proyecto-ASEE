import json


class MerchsDTO:
    def __init__(self):
        self.merchlist = []

    def insertMerch(self, elem):
        self.merchlist.append(elem)

    def merchlist_to_json(self):
        return json.dumps(self.merchlist)


class MerchDTO:
    """
    Producto de merchandising del festival (camisetas, vinilos, etc.).
    """

    def __init__(self):
        self.id = None
        self.name = None
        self.price = None
        self.image = None
        self.description = None
        self.category = None     # ropa, vinilo, accesorio, etc.
        self.stock = None

    def is_Empty(self):
        return self.id is None and self.name is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_name(self):
        return self.name

    def set_name(self, name):
        self.name = name

    def get_price(self):
        return self.price

    def set_price(self, price):
        self.price = price

    def get_image(self):
        return self.image

    def set_image(self, image):
        self.image = image

    def get_description(self):
        return self.description

    def set_description(self, description):
        self.description = description

    def get_category(self):
        return self.category

    def set_category(self, category):
        self.category = category

    def get_stock(self):
        return self.stock

    def set_stock(self, stock):
        self.stock = stock

    def merchdto_to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "image": self.image,
            "description": self.description,
            "category": self.category,
            "stock": self.stock,
        }
