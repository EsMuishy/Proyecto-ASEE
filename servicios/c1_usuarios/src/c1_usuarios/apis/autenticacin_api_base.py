# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from c1_usuarios.models.error import Error
from c1_usuarios.models.session_info import SessionInfo
from c1_usuarios.models.token_verification import TokenVerification


class BaseAutenticacinApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAutenticacinApi.subclasses = BaseAutenticacinApi.subclasses + (cls,)
    async def verify_token(
        self,
        token_verification: TokenVerification,
    ) -> SessionInfo:
        """Interacción I-01 (C8 → C1) en el inicio de sesión web. Verifica con el Admin SDK el ID token emitido por Firebase Authentication. Si el usuario no existe se da de alta con rol &#x60;client&#x60; y &#x60;version: 1&#x60;, se escribe EV-01 en el outbox y se fija el claim &#x60;role &#x3D; client&#x60; en Firebase Authentication (RN-C1-01, I-16). No llama a otros componentes del sistema, solo al servicio externo Firebase Authentication."""
        ...
