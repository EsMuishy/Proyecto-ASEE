# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from c1_usuarios.models.error import Error
from c1_usuarios.models.token_verification import TokenVerification
from c1_usuarios.models.verified_identity import VerifiedIdentity


class BaseInternoApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseInternoApi.subclasses = BaseInternoApi.subclasses + (cls,)
    async def verify_bearer_token(
        self,
        token_verification: TokenVerification,
    ) -> VerifiedIdentity:
        """Variante de I-01 (C8 → C1) para la API JSON con &#x60;Authorization: Bearer &lt;ID token&gt;&#x60;. **No se invoca en cada petición:** C8 verifica el token localmente con las claves públicas de Google y toma el rol del claim &#x60;role&#x60; (RN-C8-05, ADR-15). Solo lo llama una vez, cuando el token **no trae el claim** porque el usuario se acaba de registrar desde la app: C1 verifica el token, lo da de alta con rol &#x60;client&#x60; si no existe, fija el claim (I-16) y escribe EV-01 en el outbox, igual que &#x60;POST /auth/session&#x60;, pero sin que C8 cree sesión. La app debe refrescar después su ID token para recibir el claim. No llama a otros componentes del sistema, solo al servicio externo Firebase Authentication.  **Uso interno:** llamada entre componentes, no expuesta al cliente final a través del gateway."""
        ...
