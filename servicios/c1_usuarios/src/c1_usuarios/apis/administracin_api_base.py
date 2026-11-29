# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c1_usuarios.models.error import Error
from c1_usuarios.models.role import Role
from c1_usuarios.models.role_change import RoleChange
from c1_usuarios.models.user import User
from c1_usuarios.models.user_summary import UserSummary
from c1_usuarios.security_api import get_token_bearerAuth

class BaseAdministracinApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseAdministracinApi.subclasses = BaseAdministracinApi.subclasses + (cls,)
    async def change_user_role(
        self,
        user_id: Annotated[StrictStr, Field(description="UID de Firebase del usuario.")],
        role_change: RoleChange,
    ) -> User:
        """Interacción I-15 (C8 → C1). Solo el administrador (RN-C1-02). Secuencia (RN-C1-05, escenario E-05 de la memoria):  1. En una transacción guarda el rol nuevo, incrementa &#x60;version&#x60; y escribe EV-02 RolCambiado en &#x60;outbox_c1&#x60;. 2. Fija el claim &#x60;role&#x60; en Firebase Authentication y revoca los tokens de refresco del usuario (I-16), para que la app tenga que obtener un ID token nuevo con el rol actualizado. 3. Al recibir EV-02, C8 borra las sesiones del usuario y registra la revocación: rechaza durante una hora cualquier Bearer emitido antes del cambio (RN-C8-04, RN-C8-05, QAS-03).  Si Firebase Authentication no responde en el paso 2, el rol ya está guardado y EV-02 invalida igualmente las sesiones web; la actualización del claim y la revocación se reintentan hasta completarse (son idempotentes).  **Roles permitidos:** admin."""
        ...


    async def get_user(
        self,
        user_id: Annotated[StrictStr, Field(description="UID de Firebase del usuario.")],
    ) -> User:
        """Devuelve los datos de un usuario a partir de su identificador. Además del administrador (a través de &#x60;GET /admin/users&#x60; del gateway), la usa C8 internamente para componer respuestas que necesitan datos de un usuario (memoria, ficha de C1: operación interna). No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def list_users(
        self,
        role: Annotated[Optional[Role], Field(description="Filtra por rol.")],
        q: Annotated[Optional[StrictStr], Field(description="Busca por nombre o email.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[UserSummary]:
        """Devuelve todos los usuarios registrados, con la opción de filtrar por rol. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
