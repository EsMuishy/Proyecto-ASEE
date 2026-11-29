"""
Quien llama (RN-C8-01, RN-C8-02, RN-C8-05).

Las rutas generadas de apis/ no reciben la cookie ni el token de la peticion, asi que un middleware
propio de C8 los deja en un contextvar y la logica los lee con usuario():

  - Con la cookie `session_id` (web) se busca la sesion en user_sessions.
  - Con `Authorization: Bearer <ID token de Firebase>` (app) el token se verifica en local, sin llamar a
    C1 (ADR-15): se toma el claim `role` y se da 401 si el token se emitio antes de una revocacion de rol
    (role_revocations, EV-02). En modo memoria se aceptan los tokens demo-client, demo-provider y demo-admin.
  - 401 si no hay sesion ni token validos, 403 si el rol no esta entre los permitidos (x-roles).

El user_id sale siempre de aqui, nunca del cuerpo de la peticion (RN-C8-02). La cabecera Authorization que
entra a C8 es la de Firebase; la que sale hacia C1-C7 la construye llamadas.py con el contexto firmado.
"""
import contextvars
from datetime import timezone

from ..dao.factory import get_factory
from ..dao.interfaceAuthDAO import TokenNoValido
from . import llamadas
from .comun import Contexto, ErrorApi

COOKIE = "session_id"
ROLES = ("client", "provider", "admin")

# (valor de la cookie session_id o None, ID token del Authorization Bearer o None) de la peticion actual
_credenciales: contextvars.ContextVar = contextvars.ContextVar("credenciales", default=(None, None))


def _leer_cookie(valor):
    for trozo in valor.split(";"):
        nombre, _, contenido = trozo.strip().partition("=")
        if nombre == COOKIE and contenido:
            return contenido
    return None


class MiddlewareSesion:
    """Guarda la cookie de sesion y el Bearer de cada peticion para que la logica los lea con usuario()."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        cookie = bearer = None
        for nombre, valor in scope.get("headers", []):
            if nombre == b"cookie":
                cookie = _leer_cookie(valor.decode("latin-1")) or cookie
            elif nombre == b"authorization" and valor.lower().startswith(b"bearer "):
                bearer = valor[7:].decode("latin-1").strip() or None
        marca = _credenciales.set((cookie, bearer))
        try:
            await self.app(scope, receive, send)
        finally:
            _credenciales.reset(marca)


def instalar_middleware(app):
    app.add_middleware(MiddlewareSesion)


def cookie_de_sesion():
    """El session_id de la cookie de la peticion actual (puede no ser valido) o None."""
    return _credenciales.get()[0]


def _desde_cookie(session_id):
    sesion = get_factory().getSessionDAO().get_session(session_id)
    return Contexto(user_id=sesion["user_id"], role=sesion["role"]) if sesion else None


def _desde_bearer(id_token):
    """Verifica el ID token en local. 401 si no vale o si es anterior a un cambio de rol (RN-C8-05)."""
    try:
        datos = get_factory().getAuthDAO().verify_id_token(id_token)
    except TokenNoValido:
        raise ErrorApi.no_autenticado("El ID token no es válido o ha caducado.")
    rol = datos.get("role")
    uid = datos["uid"]
    if rol is None:
        # Usuario recien registrado desde la app: el token aun no trae el claim `role`. C1 lo da de
        # alta (si no existia) y fija el claim; se llama una sola vez, no en cada peticion.
        estado, identidad = llamadas.reenviar("c1", "POST", "/auth/verify", cuerpo={"id_token": id_token})
        if estado != 200 or not identidad:
            raise ErrorApi.no_autenticado("El ID token no es válido o ha caducado.")
        uid, rol = identidad["user_id"], identidad["role"]
    revocacion = get_factory().getRevocationDAO().get_revocation(uid)
    if revocacion is not None and datos["iat"] < int(revocacion["occurred_at"].astimezone(timezone.utc).timestamp()):
        raise ErrorApi.no_autenticado("El rol del usuario ha cambiado: hay que volver a iniciar sesión.")
    if rol not in ROLES:
        raise ErrorApi.no_autenticado("El token no trae un rol válido.")
    return Contexto(user_id=uid, role=rol)


def identificar():
    """Contexto {user_id, role} de quien llama, o 401."""
    cookie, bearer = _credenciales.get()
    if cookie is not None:
        ctx = _desde_cookie(cookie)
        if ctx is not None:
            return ctx
    if bearer is not None:
        return _desde_bearer(bearer)
    raise ErrorApi.no_autenticado()


def usuario(*roles):
    """Para las operaciones protegidas: 401 sin sesion, 403 si el rol no esta en `roles` (x-roles)."""
    ctx = identificar()
    if roles and ctx.role not in roles:
        raise ErrorApi.prohibido()
    return ctx


def usuario_opcional():
    """Para las operaciones publicas: el usuario si hay una sesion o un token validos, y si no, un
    visitante (None). Una cookie caducada no estropea las paginas publicas."""
    try:
        return identificar()
    except ErrorApi as e:
        if e.status == 401:
            return None
        raise
