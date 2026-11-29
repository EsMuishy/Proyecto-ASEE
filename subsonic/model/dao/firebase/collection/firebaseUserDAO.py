from ....dao.interfaceUserDAO import InterfaceUserDAO
from ....dto.userDTO import UserDTO


class FirebaseUserDAO(InterfaceUserDAO):
    def __init__(self, collection, connector):
        self.collection = collection
        self.firebaseConnector = connector

    def checking_user(self, token):
        """
        Verifica el token de Firebase. Si el usuario no existe en Firestore,
        lo crea automáticamente con rol 'client' por defecto.
        Devuelve el UserDTO serializado a JSON.
        """
        user_token = self.firebaseConnector.verify_token(token)
        user_id = user_token.get("uid")
        email = user_token.get("email", "")
        user_dto = UserDTO()

        if not user_id:
            return user_dto.userdto_to_json()

        try:
            query = self.collection.where("user_id", "==", user_id).limit(1).stream()
            user_res = next(query, None)

            if not user_res or not user_res.exists:
                # Auto-registro: nuevo usuario con rol cliente por defecto
                new_data = {
                    "user_id": user_id,
                    "email": email,
                    "name": user_token.get("name", ""),
                    "address": "",
                    "role": "client",
                    "service_type": "",
                    "service_description": "",
                }
                self.collection.document(user_id).set(new_data)
                user_data = new_data
            else:
                user_data = user_res.to_dict()

            user_dto.set_id(user_data.get("user_id", ""))
            user_dto.set_email(user_data.get("email", ""))
            user_dto.set_name(user_data.get("name", ""))
            user_dto.set_address(user_data.get("address", ""))
            user_dto.set_role(user_data.get("role", "client"))
            user_dto.set_service_type(user_data.get("service_type", ""))
            user_dto.set_service_description(user_data.get("service_description", ""))
            user_dto.set_exp(user_token.get("exp"))

            session = {
                "id_user": user_dto.get_id(),
                "email_user": user_dto.get_email(),
                "name": user_dto.get_name(),
                "role": user_dto.get_role(),
                "exp": user_dto.get_exp(),
            }
            user_dto.set_session(session)
            return user_dto.userdto_to_json()
        except Exception as e:
            print(e)
            return user_dto.userdto_to_json()

    def get_user(self, user_id):
        user_dto = UserDTO()
        try:
            doc = self.collection.document(user_id).get()
            if doc.exists:
                d = doc.to_dict()
                user_dto.set_id(d.get("user_id", ""))
                user_dto.set_email(d.get("email", ""))
                user_dto.set_name(d.get("name", ""))
                user_dto.set_address(d.get("address", ""))
                user_dto.set_role(d.get("role", "client"))
                user_dto.set_service_type(d.get("service_type", ""))
                user_dto.set_service_description(d.get("service_description", ""))
        except Exception as e:
            print(e)
        return user_dto.userdto_to_json()

    def create_user(self, user_dto):
        try:
            data = {
                "user_id": user_dto.get_id(),
                "email": user_dto.get_email(),
                "name": user_dto.get_name(),
                "address": user_dto.get_address(),
                "role": user_dto.get_role(),
                "service_type": user_dto.get_service_type() or "",
                "service_description": user_dto.get_service_description() or "",
            }
            self.collection.document(user_dto.get_id()).set(data)
            return True
        except Exception as e:
            print(e)
            return False

    def update_user(self, user_id, data):
        """
        Actualiza solo campos permitidos. Un usuario solo puede modificar
        su propio documento (la comprobación de propiedad se hace en el controller).
        """
        try:
            allowed = {"name", "address", "email",
                       "service_type", "service_description"}
            clean = {k: v for k, v in data.items() if k in allowed}
            if clean:
                self.collection.document(user_id).update(clean)
            return True
        except Exception as e:
            print(e)
            return False

    def get_providers(self):
        """
        Devuelve los proveedores (rol 'provider') con su tipo de servicio y
        descripcion, para la pagina publica de publicidad de servicios.
        Solo expone datos no sensibles (nombre, servicio, descripcion).
        """
        import json
        providers = []
        try:
            query = self.collection.where("role", "==", "provider").stream()
            for doc in query:
                d = doc.to_dict()
                providers.append({
                    "name": d.get("name", ""),
                    "service_type": d.get("service_type", ""),
                    "service_description": d.get("service_description", ""),
                })
        except Exception as e:
            print(e)
        return json.dumps(providers)

    def get_all_users(self):
        """Todos los usuarios (para el panel de administracion)."""
        import json
        users = []
        try:
            for doc in self.collection.stream():
                d = doc.to_dict()
                users.append({
                    "id": d.get("user_id", doc.id),
                    "name": d.get("name", ""),
                    "email": d.get("email", ""),
                    "role": d.get("role", ""),
                    "service_type": d.get("service_type", ""),
                })
        except Exception as e:
            print(e)
        return json.dumps(users)
