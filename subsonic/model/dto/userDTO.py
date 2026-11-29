# model/dto/userDTO.py
import json


class UserDTO:
    """
    Usuario de la plataforma Subsonic.
    role puede ser: "visitor", "client", "provider" o "admin".
    Para proveedores se rellenan service_type y service_description.
    """

    def __init__(self):
        self.id = None
        self.email = None
        self.name = None
        self.address = None
        self.role = None
        self.service_type = None          # solo proveedores (comida, bebida, merch...)
        self.service_description = None   # solo proveedores
        self.exp = None
        self.session = None

    def is_Empty(self):
        return (self.id is None and self.email is None and self.role is None
                and self.exp is None and self.session is None)

    # id
    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    # email
    def get_email(self):
        return self.email

    def set_email(self, email):
        self.email = email

    # name
    def get_name(self):
        return self.name

    def set_name(self, name):
        self.name = name

    # address
    def get_address(self):
        return self.address

    def set_address(self, address):
        self.address = address

    # role
    def get_role(self):
        return self.role

    def set_role(self, role):
        self.role = role

    # service_type
    def get_service_type(self):
        return self.service_type

    def set_service_type(self, service_type):
        self.service_type = service_type

    # service_description
    def get_service_description(self):
        return self.service_description

    def set_service_description(self, service_description):
        self.service_description = service_description

    # exp
    def get_exp(self):
        return self.exp

    def set_exp(self, exp):
        self.exp = exp

    # session
    def get_session(self):
        return self.session

    def set_session(self, session):
        self.session = session

    def userdto_to_dict(self):
        return {
            "id": self.get_id(),
            "email": self.get_email(),
            "name": self.get_name(),
            "address": self.get_address(),
            "role": self.get_role(),
            "service_type": self.get_service_type(),
            "service_description": self.get_service_description(),
            "exp": self.get_exp(),
            "session": self.get_session(),
        }

    def userdto_to_json(self):
        return json.dumps(self.userdto_to_dict())
