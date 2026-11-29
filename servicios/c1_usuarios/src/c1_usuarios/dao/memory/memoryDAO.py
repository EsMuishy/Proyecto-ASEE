# dao/memory/memoryDAO.py
"""DAOs de C1 con datos en memoria. Devuelven los modelos generados (DTO)."""
import base64

from ...models.payment_method import PaymentMethod
from ...models.user import User
from ..interfaceAuthDAO import InterfaceAuthDAO, TokenNoValido
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfacePaymentMethodDAO import InterfacePaymentMethodDAO
from ..interfacePhotoDAO import InterfacePhotoDAO
from ..interfaceUserDAO import InterfaceUserDAO
from . import memory_store as store


class MemoryUserDAO(InterfaceUserDAO):

    def get_users(self):
        return [User(**u) for u in store.USERS.values()]

    def get_user(self, user_id):
        datos = store.USERS.get(user_id)
        return User(**datos) if datos else None

    def create_user_if_absent(self, user, evento=None):
        if user.user_id in store.USERS:
            return self.get_user(user.user_id), False
        store.USERS[user.user_id] = user.model_dump(mode="json")
        if evento:
            store.OUTBOX.append(evento)
        return user, True

    def update_user(self, user_id, cambios, evento=None):
        datos = store.USERS.get(user_id)
        if datos is None:
            return None
        datos.update(cambios)
        datos["version"] = (datos.get("version") or 1) + 1
        user = User(**datos)
        if evento:
            store.OUTBOX.append(evento(user))
        return user

    def set_claim_pending(self, user_id, pendiente):
        store.USERS[user_id]["claim_pendiente"] = pendiente

    def get_claims_pending(self):
        return [User(**u) for u in store.USERS.values() if u.get("claim_pendiente")]


class MemoryPaymentMethodDAO(InterfacePaymentMethodDAO):

    def get_payment_methods(self, user_id):
        return [PaymentMethod(**pm) for pm in store.PAYMENT_METHODS.get(user_id, [])]

    def add_payment_method(self, user_id, payment_method):
        store.PAYMENT_METHODS.setdefault(user_id, []).append(payment_method.model_dump())

    def save_payment_methods(self, user_id, payment_methods):
        store.PAYMENT_METHODS[user_id] = [pm.model_dump() for pm in payment_methods]


class MemoryOutboxDAO(InterfaceOutboxDAO):

    def get_events(self):
        return list(store.OUTBOX)

    def get_pending(self):
        return [e for e in store.OUTBOX if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        for evento in store.OUTBOX:
            if evento["event_uuid"] == event_uuid:
                evento["published_at"] = published_at


class MemoryAuthDAO(InterfaceAuthDAO):
    """Acepta los ID token demo-client, demo-provider y demo-admin."""

    def verify_id_token(self, id_token):
        identidad = store.TOKENS_DEMO.get(id_token)
        if identidad is None:
            raise TokenNoValido("Token desconocido")
        return dict(identidad)

    def set_role(self, user_id, role, revocar=False):
        if not store.AUTH_DISPONIBLE:
            raise ConnectionError("Firebase Authentication no responde")
        store.CLAIMS[user_id] = role
        if revocar:
            store.REVOCADOS.add(user_id)


class MemoryPhotoDAO(InterfacePhotoDAO):
    """Guarda la imagen dentro de la propia URL (data: URL), sin Storage."""

    def save_photo(self, user_id, contenido, content_type):
        url = f"data:{content_type};base64,{base64.b64encode(contenido).decode()}"
        store.FOTOS[user_id] = url
        return url

    def delete_photo(self, user_id):
        store.FOTOS.pop(user_id, None)
