"""Sesion web de C8 (tag Autenticacion de c8-gateway.yaml): POST/DELETE /auth/session y /auth/demo-session."""
from fastapi import Response
from fastapi.responses import JSONResponse

from ..apis.autenticacin_api_base import BaseAutenticacinApi
from ..dao.factory import get_factory
from . import llamadas
from .comun import ErrorApi
from .delegar import respuesta
from .sesion import COOKIE, cookie_de_sesion

VIDA_COOKIE = 3600       # 1 hora, igual que la sesion en user_sessions


def _cerrar_la_anterior():
    """Si la peticion ya traia una sesion, se cierra: iniciar sesion siempre da un session_id nuevo."""
    anterior = cookie_de_sesion()
    if anterior:
        get_factory().getSessionDAO().delete_session(anterior)


def _con_cookie(user_id, role):
    """Crea la sesion y devuelve LoginResult con la cookie `session_id`. La cookie solo lleva un token
    aleatorio de 256 bits, ningun dato del usuario (RN-C8-03)."""
    _cerrar_la_anterior()
    sesion = get_factory().getSessionDAO().create_session(user_id, role)
    r = JSONResponse(content={"success": True, "role": role})
    r.set_cookie(COOKIE, sesion["session_id"], httponly=True, samesite="lax", max_age=VIDA_COOKIE)
    return r


class Autenticacion(BaseAutenticacinApi):

    async def login(self, login_request):
        """I-01 (C8 -> C1): C1 verifica el ID token y da de alta al usuario si no existia."""
        estado, identidad = llamadas.reenviar("c1", "POST", "/auth/session", cuerpo={"id_token": login_request.id_token})
        if estado != 200:
            return respuesta(estado, identidad)       # 400 o 401 de C1, tal cual
        return _con_cookie(identidad["user_id"], identidad["role"])

    async def demo_login(self, demo_login_request):
        """Solo en modo demostracion (RN-C8-06): con Firebase la operacion no existe (404), salvo con el
        emulador de Firebase de docker-compose.yml, que tiene los usuarios demo."""
        if not get_factory().getAuthDAO().acceso_demo():
            raise ErrorApi.no_encontrado("La operación no existe: el sistema no está en modo demostración.")
        rol = demo_login_request.role.value
        return _con_cookie(f"demo_{rol}", rol)

    async def logout(self):
        anterior = cookie_de_sesion()
        if anterior:
            get_factory().getSessionDAO().delete_session(anterior)
        r = Response(status_code=204)
        r.delete_cookie(COOKIE)
        return r
