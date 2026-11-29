"""POST /auth/verify: variante de I-01 para la API JSON con Bearer (uso interno de C8)."""
from ..apis.interno_api_base import BaseInternoApi
from ..models.verified_identity import VerifiedIdentity
from .identidad import identidad


class Interno(BaseInternoApi):

    async def verify_bearer_token(self, token_verification):
        user, _, _ = identidad(token_verification.id_token)
        return VerifiedIdentity(user_id=user.user_id, role=user.role, name=user.name, email=user.email)
