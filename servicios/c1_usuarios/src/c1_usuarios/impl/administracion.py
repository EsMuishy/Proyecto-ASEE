"""Gestion de usuarios por el administrador (tag Administración de c1-usuarios.yaml)."""
from ..apis.administracin_api_base import BaseAdministracinApi
from ..dao.factory import get_factory
from ..models.user_summary import UserSummary
from .comun import ErrorApi, requerir_rol
from .eventos import evento
from .identidad import fijar_claim, reintentar_claims


def _buscar(user_id):
    user = get_factory().getUserDAO().get_user(user_id)
    if user is None:
        raise ErrorApi.no_encontrado("No existe el usuario.")
    return user


class Administracion(BaseAdministracinApi):

    async def list_users(self, role, q, limit, offset):
        requerir_rol("admin")
        usuarios = get_factory().getUserDAO().get_users()
        if role:
            usuarios = [u for u in usuarios if u.role == role]
        if q:
            texto = q.lower()
            usuarios = [u for u in usuarios if texto in (u.name or "").lower() or texto in u.email.lower()]
        usuarios.sort(key=lambda u: (u.name or u.email).lower())
        inicio = offset or 0
        return [UserSummary(user_id=u.user_id, name=u.name, email=u.email, role=u.role,
                            service_type=u.service_type or None)
                for u in usuarios[inicio:inicio + (limit or 50)]]

    async def get_user(self, user_id):
        requerir_rol("admin")
        return _buscar(user_id)

    async def change_user_role(self, user_id, role_change):
        ctx = requerir_rol("admin")   # RN-C1-02
        user = _buscar(user_id)
        nuevo = role_change.role.value
        if user_id == ctx.user_id and nuevo != "admin":
            raise ErrorApi.conflicto("Un administrador no puede quitarse su propio rol.")
        if user.role.value == nuevo:
            return user
        anterior = user.role.value
        # RN-C1-05 paso 1: rol nuevo + version + EV-02 en una transaccion.
        user = get_factory().getUserDAO().update_user(
            user_id, {"role": nuevo},
            lambda u: evento("RolCambiado", u, {"user_id": user_id, "old_role": anterior, "new_role": nuevo}))
        # Paso 2 (I-16): claim 'role' y revocacion de los tokens de refresco; si Firebase
        # Authentication no responde queda pendiente y se reintenta.
        reintentar_claims()
        fijar_claim(user, revocar=True)
        return user
