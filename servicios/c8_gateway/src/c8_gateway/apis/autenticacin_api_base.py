# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from typing import Any
from c8_gateway.models.demo_login_request import DemoLoginRequest
from c8_gateway.models.error import Error
from c8_gateway.models.login_request import LoginRequest
from c8_gateway.models.login_result import LoginResult


class BaseAutenticacinApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAutenticacinApi.subclasses = BaseAutenticacinApi.subclasses + (cls,)
    async def demo_login(
        self,
        demo_login_request: DemoLoginRequest,
    ) -> LoginResult:
        """Entra como &#x60;demo_client&#x60;, &#x60;demo_provider&#x60; o &#x60;demo_admin&#x60; sin credenciales. **Solo existe en modo demostración**, con datos en memoria y sin conexión (RNF-04, QAS-08); en el despliegue con Firebase no está disponible y responde 404, de modo que no es una puerta trasera sobre datos reales (RN-C8-06, ADR-09). No requiere comunicación con otros componentes."""
        ...


    async def login(
        self,
        login_request: LoginRequest,
    ) -> LoginResult:
        """Recibe el ID token obtenido en el navegador con Firebase Authentication. La cookie de sesión que se devuelve solo contiene un token aleatorio, ningún dato del usuario (RN-C8-03).  **Comunicación síncrona de tipo comando:** C8 → C1 · &#x60;POST /auth/session&#x60; (I-01). C1 verifica el token y, si el usuario no existía, lo da de alta."""
        ...


    async def logout(
        self,
    ) -> None:
        """No requiere comunicación con otros componentes."""
        ...
