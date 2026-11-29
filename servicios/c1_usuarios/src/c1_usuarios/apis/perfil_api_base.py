# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictBytes, StrictStr
from typing import Any, List, Tuple, Union
from typing_extensions import Annotated
from c1_usuarios.models.error import Error
from c1_usuarios.models.payment_method import PaymentMethod
from c1_usuarios.models.payment_method_create import PaymentMethodCreate
from c1_usuarios.models.set_default_payment_method_request import SetDefaultPaymentMethodRequest
from c1_usuarios.models.user import User
from c1_usuarios.models.user_update import UserUpdate
from c1_usuarios.security_api import get_token_bearerAuth

class BasePerfilApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BasePerfilApi.subclasses = BasePerfilApi.subclasses + (cls,)
    async def add_my_payment_method(
        self,
        payment_method_create: PaymentMethodCreate,
    ) -> PaymentMethod:
        """Recibe el token generado por la pasarela de pago en el navegador; el número de tarjeta nunca llega a Subsonic. No requiere comunicación con otros componentes. Los métodos de pago se guardan para la futura integración con una pasarela de pago, que queda fuera del alcance de esta versión (memoria, sección 1.3): todavía no los usa ninguna compra de C5 ni de C6.  **Roles permitidos:** client."""
        ...


    async def delete_my_payment_method(
        self,
        payment_method_id: Annotated[StrictStr, Field(description="Identificador del método de pago.")],
    ) -> None:
        """Elimina un método de pago del usuario autenticado. Si era el predeterminado, ninguno queda marcado como tal. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def delete_my_photo(
        self,
    ) -> None:
        """Elimina la foto de perfil del usuario autenticado; a partir de ese momento &#x60;photo_url&#x60; vale null. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
        ...


    async def get_my_profile(
        self,
    ) -> User:
        """Interacción I-02 (C8 → C1). Devuelve el perfil del usuario autenticado, identificado por el contexto de seguridad. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
        ...


    async def list_my_payment_methods(
        self,
    ) -> List[PaymentMethod]:
        """Nunca se devuelven números completos de tarjeta: solo datos tokenizados. No requiere comunicación con otros componentes. Los métodos de pago se guardan para la futura integración con una pasarela de pago, que queda fuera del alcance de esta versión (memoria, sección 1.3): todavía no los usa ninguna compra de C5 ni de C6.  **Roles permitidos:** client."""
        ...


    async def set_default_payment_method(
        self,
        payment_method_id: Annotated[StrictStr, Field(description="Identificador del método de pago.")],
        set_default_payment_method_request: SetDefaultPaymentMethodRequest,
    ) -> PaymentMethod:
        """Marca el método de pago indicado como predeterminado y desmarca el anterior. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def update_my_profile(
        self,
        user_update: UserUpdate,
    ) -> User:
        """Interacción I-02 (C8 → C1). Solo se pueden modificar los campos de &#x60;UserUpdate&#x60; (RN-C1-03). Los campos de servicio solo se admiten si el rol es &#x60;provider&#x60;. Si cambia &#x60;recommendations_opt_in&#x60; se escribe EV-16 en el outbox en la misma transacción (RN-C1-06); al recibirlo con &#x60;false&#x60;, C7 borra la afinidad del usuario (RN-C7-05, QAS-07). No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
        ...


    async def upload_my_photo(
        self,
        file: Annotated[Union[StrictBytes, StrictStr, Tuple[StrictStr, StrictBytes]], Field(description="Fichero de imagen.")],
    ) -> User:
        """Imagen JPEG, PNG o WebP de como máximo 2 MB. Se almacena en Firebase Storage y se guarda su URL en &#x60;photo_url&#x60;. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
        ...
