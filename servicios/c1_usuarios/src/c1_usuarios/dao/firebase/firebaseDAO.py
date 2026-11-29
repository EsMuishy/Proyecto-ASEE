# dao/firebase/firebaseDAO.py
"""
DAOs de C1 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  users/{user_id}                         perfil, rol y version
  users/{user_id}/payment_methods/{id}    metodos de pago tokenizados
  outbox_c1/{event_uuid}                  eventos de dominio pendientes de publicar (ADR-13)
La foto de perfil se guarda en Firebase Storage, en users/{user_id}/photo.
"""
import uuid
from urllib.parse import quote

from ...models.payment_method import PaymentMethod
from ...models.user import User
from ..interfaceAuthDAO import InterfaceAuthDAO, TokenNoValido
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfacePaymentMethodDAO import InterfacePaymentMethodDAO
from ..interfacePhotoDAO import InterfacePhotoDAO
from ..interfaceUserDAO import InterfaceUserDAO

USERS = "users"
OUTBOX = "outbox_c1"


def a_user(user_id, d):
    """Documento de users -> User. Los usuarios creados por PI guardan "" en los campos vacios
    y no tienen los campos nuevos: se rellenan con sus valores por defecto."""
    return User(user_id=user_id, email=d.get("email") or "", name=d.get("name") or None,
                address=d.get("address") or None, role=d.get("role") or "client",
                photo_url=d.get("photo_url") or None, service_type=d.get("service_type") or None,
                service_description=d.get("service_description") or None,
                recommendations_opt_in=bool(d.get("recommendations_opt_in", False)),
                created_at=d.get("created_at"), version=d.get("version") or 1)


class FirebaseUserDAO(InterfaceUserDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, user_id):
        return self.conector.coleccion(USERS).document(user_id)

    def _guardar_evento(self, transaccion, evento):
        transaccion.set(self.conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)

    def get_users(self):
        return [a_user(doc.id, doc.to_dict()) for doc in self.conector.coleccion(USERS).stream()]

    def get_user(self, user_id):
        doc = self._ref(user_id).get()
        return a_user(doc.id, doc.to_dict()) if doc.exists else None

    def create_user_if_absent(self, user, evento=None):
        def alta(transaccion):
            ref = self._ref(user.user_id)
            doc = ref.get(transaction=transaccion)
            if doc.exists:
                return a_user(doc.id, doc.to_dict()), False
            transaccion.set(ref, user.model_dump(mode="json"))
            if evento:
                self._guardar_evento(transaccion, evento)
            return user, True
        return self.conector.transaccion(alta)

    def update_user(self, user_id, cambios, evento=None):
        def cambio(transaccion):
            ref = self._ref(user_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            nuevos = {**cambios, "version": (datos.get("version") or 1) + 1}
            user = a_user(user_id, {**datos, **nuevos})
            transaccion.update(ref, nuevos)
            if evento:
                self._guardar_evento(transaccion, evento(user))
            return user
        return self.conector.transaccion(cambio)

    def set_claim_pending(self, user_id, pendiente):
        self._ref(user_id).update({"claim_pendiente": pendiente})

    def get_claims_pending(self):
        consulta = self.conector.coleccion(USERS).where("claim_pendiente", "==", True)
        return [a_user(doc.id, doc.to_dict()) for doc in consulta.stream()]


class FirebasePaymentMethodDAO(InterfacePaymentMethodDAO):

    def __init__(self, conector):
        self.conector = conector

    def _coleccion(self, user_id):
        return self.conector.coleccion(USERS).document(user_id).collection("payment_methods")

    def get_payment_methods(self, user_id):
        metodos = [PaymentMethod(**doc.to_dict()) for doc in self._coleccion(user_id).stream()]
        return sorted(metodos, key=lambda pm: pm.payment_method_id)

    def add_payment_method(self, user_id, payment_method):
        self._coleccion(user_id).document(payment_method.payment_method_id).set(payment_method.model_dump())

    def save_payment_methods(self, user_id, payment_methods):
        coleccion = self._coleccion(user_id)
        quedan = {pm.payment_method_id for pm in payment_methods}
        lote = self.conector.lote()
        for doc in coleccion.stream():
            if doc.id not in quedan:
                lote.delete(doc.reference)
        for pm in payment_methods:
            lote.set(coleccion.document(pm.payment_method_id), pm.model_dump())
        lote.commit()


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


class FirebaseAuthDAO(InterfaceAuthDAO):

    def __init__(self, conector):
        self.conector = conector

    def verify_id_token(self, id_token):
        from firebase_admin import auth
        try:
            datos = auth.verify_id_token(id_token, app=self.conector.app, check_revoked=True)
        except (ValueError, auth.InvalidIdTokenError, auth.UserDisabledError) as e:
            # InvalidIdTokenError incluye los tokens caducados y los revocados
            raise TokenNoValido(str(e)) from e
        return {"uid": datos["uid"], "email": datos.get("email") or "", "name": datos.get("name") or ""}

    def set_role(self, user_id, role, revocar=False):
        from firebase_admin import auth
        try:
            auth.set_custom_user_claims(user_id, {"role": role}, app=self.conector.app)
            if revocar:
                auth.revoke_refresh_tokens(user_id, app=self.conector.app)
        except auth.UserNotFoundError:
            pass   # usuario que no existe en Authentication (p. ej. creado a mano): no hay claim que fijar


class FirebasePhotoDAO(InterfacePhotoDAO):

    def __init__(self, conector):
        self.conector = conector

    def save_photo(self, user_id, contenido, content_type):
        bucket = self.conector.bucket()
        ruta = f"users/{user_id}/photo"
        blob = bucket.blob(ruta)
        # Token de descarga de Firebase: la URL funciona sin hacer publico el bucket.
        token = str(uuid.uuid4())
        blob.metadata = {"firebaseStorageDownloadTokens": token}
        blob.upload_from_string(contenido, content_type=content_type)
        return (f"https://firebasestorage.googleapis.com/v0/b/{bucket.name}/o/{quote(ruta, safe='')}"
                f"?alt=media&token={token}")

    def delete_photo(self, user_id):
        from google.api_core.exceptions import NotFound
        try:
            self.conector.bucket().blob(f"users/{user_id}/photo").delete()
        except NotFound:
            pass
