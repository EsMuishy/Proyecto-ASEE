"""POST /auth/session: I-01 (C8 -> C1) en el inicio de sesion web."""
from ..apis.autenticacin_api_base import BaseAutenticacinApi
from ..models.session_info import SessionInfo
from .identidad import identidad


class Autenticacion(BaseAutenticacinApi):

    async def verify_token(self, token_verification):
        user, nuevo, caduca = identidad(token_verification.id_token)
        return SessionInfo(user_id=user.user_id, email=user.email, name=user.name, role=user.role,
                           expires_at=caduca, new_user=nuevo)
