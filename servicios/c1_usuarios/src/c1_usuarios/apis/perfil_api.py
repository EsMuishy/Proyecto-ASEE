# coding: utf-8

from fastapi import File, UploadFile

from typing import Dict, List  # noqa: F401
import importlib
import pkgutil

from c1_usuarios.apis.perfil_api_base import BasePerfilApi
import c1_usuarios.impl

from fastapi import (  # noqa: F401
    APIRouter,
    Body,
    Cookie,
    Depends,
    Form,
    Header,
    HTTPException,
    Path,
    Query,
    Response,
    Security,
    status,
)

from c1_usuarios.models.extra_models import TokenModel  # noqa: F401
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

router = APIRouter()

ns_pkg = c1_usuarios.impl
for _, name, _ in pkgutil.iter_modules(ns_pkg.__path__, ns_pkg.__name__ + "."):
    importlib.import_module(name)


@router.post(
    "/users/me/payment-methods",
    status_code=201,
    responses={
        201: {"model": PaymentMethod, "description": "Método de pago creado."},
        400: {"model": Error, "description": "Datos no válidos o token rechazado por la pasarela de pago."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Perfil"],
    summary="Añadir un método de pago",
    response_model_by_alias=True,
)
async def add_my_payment_method(
    payment_method_create: PaymentMethodCreate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> PaymentMethod:
    """Recibe el token generado por la pasarela de pago en el navegador; el número de tarjeta nunca llega a Subsonic. No requiere comunicación con otros componentes. Los métodos de pago se guardan para la futura integración con una pasarela de pago, que queda fuera del alcance de esta versión (memoria, sección 1.3): todavía no los usa ninguna compra de C5 ni de C6.  **Roles permitidos:** client."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().add_my_payment_method(payment_method_create)


@router.delete(
    "/users/me/payment-methods/{payment_method_id}",
    status_code=204,
    responses={
        204: {"description": "Eliminado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Perfil"],
    summary="Eliminar un método de pago",
    response_model_by_alias=True,
)
async def delete_my_payment_method(
    payment_method_id: Annotated[StrictStr, Field(description="Identificador del método de pago.")] = Path(..., description="Identificador del método de pago."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Elimina un método de pago del usuario autenticado. Si era el predeterminado, ninguno queda marcado como tal. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().delete_my_payment_method(payment_method_id)


@router.delete(
    "/users/me/photo",
    status_code=204,
    responses={
        204: {"description": "Foto eliminada."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Perfil"],
    summary="Eliminar mi foto de perfil",
    response_model_by_alias=True,
)
async def delete_my_photo(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> None:
    """Elimina la foto de perfil del usuario autenticado; a partir de ese momento &#x60;photo_url&#x60; vale null. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().delete_my_photo()


@router.get(
    "/users/me",
    responses={
        200: {"model": User, "description": "Perfil del usuario autenticado."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Perfil"],
    summary="Obtener mi perfil",
    response_model_by_alias=True,
)
async def get_my_profile(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """Interacción I-02 (C8 → C1). Devuelve el perfil del usuario autenticado, identificado por el contexto de seguridad. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().get_my_profile()


@router.get(
    "/users/me/payment-methods",
    responses={
        200: {"model": List[PaymentMethod], "description": "Métodos de pago guardados."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
    },
    tags=["Perfil"],
    summary="Listar mis métodos de pago",
    response_model_by_alias=True,
)
async def list_my_payment_methods(
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> List[PaymentMethod]:
    """Nunca se devuelven números completos de tarjeta: solo datos tokenizados. No requiere comunicación con otros componentes. Los métodos de pago se guardan para la futura integración con una pasarela de pago, que queda fuera del alcance de esta versión (memoria, sección 1.3): todavía no los usa ninguna compra de C5 ni de C6.  **Roles permitidos:** client."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().list_my_payment_methods()


@router.patch(
    "/users/me/payment-methods/{payment_method_id}",
    responses={
        200: {"model": PaymentMethod, "description": "Actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
        403: {"model": Error, "description": "Autenticado, pero el rol no permite esta operación."},
        404: {"model": Error, "description": "El recurso solicitado no existe."},
    },
    tags=["Perfil"],
    summary="Marcar un método de pago como predeterminado",
    response_model_by_alias=True,
)
async def set_default_payment_method(
    payment_method_id: Annotated[StrictStr, Field(description="Identificador del método de pago.")] = Path(..., description="Identificador del método de pago."),
    set_default_payment_method_request: SetDefaultPaymentMethodRequest = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> PaymentMethod:
    """Marca el método de pago indicado como predeterminado y desmarca el anterior. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().set_default_payment_method(payment_method_id, set_default_payment_method_request)


@router.patch(
    "/users/me",
    responses={
        200: {"model": User, "description": "Perfil actualizado."},
        400: {"model": Error, "description": "Petición mal formada o con datos no válidos."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Perfil"],
    summary="Actualizar mi perfil",
    response_model_by_alias=True,
)
async def update_my_profile(
    user_update: UserUpdate = Body(None, description=""),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """Interacción I-02 (C8 → C1). Solo se pueden modificar los campos de &#x60;UserUpdate&#x60; (RN-C1-03). Los campos de servicio solo se admiten si el rol es &#x60;provider&#x60;. Si cambia &#x60;recommendations_opt_in&#x60; se escribe EV-16 en el outbox en la misma transacción (RN-C1-06); al recibirlo con &#x60;false&#x60;, C7 borra la afinidad del usuario (RN-C7-05, QAS-07). No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().update_my_profile(user_update)


@router.put(
    "/users/me/photo",
    responses={
        200: {"model": User, "description": "Foto actualizada."},
        400: {"model": Error, "description": "Formato no admitido o tamaño superior a 2 MB."},
        401: {"model": Error, "description": "Falta la autenticación o el token no es válido."},
    },
    tags=["Perfil"],
    summary="Subir o cambiar mi foto de perfil",
    response_model_by_alias=True,
)
async def upload_my_photo(
    file: UploadFile = File(..., description="Fichero de imagen."),
    token_bearerAuth: TokenModel = Security(
        get_token_bearerAuth
    ),
) -> User:
    """Imagen JPEG, PNG o WebP de como máximo 2 MB. Se almacena en Firebase Storage y se guarda su URL en &#x60;photo_url&#x60;. No requiere comunicación con otros componentes.  **Roles permitidos:** client, provider, admin."""
    if not BasePerfilApi.subclasses:
        raise HTTPException(status_code=500, detail="Not implemented")
    return await BasePerfilApi.subclasses[0]().upload_my_photo(file)
