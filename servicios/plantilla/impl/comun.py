"""
comun.py — Piezas comunes a todos los microservicios de Subsonic (copiadas por
servicios/generar.py la primera vez que se genera cada uno).

  - ErrorApi y los manejadores que devuelven los errores con el esquema `Error`
    de los YAML ({success, code, error, details}) y sin usar 422 (400 en su lugar).
  - El contexto de seguridad {user_id, role} que construye C8 y propaga firmado en
    la cabecera `Authorization: Bearer ...` (memoria 7.2 y ADR-11). Cada microservicio
    lo lee sin volver a consultar el rol a C1.
  - evento_dominio(), que construye el sobre de los eventos de dominio para el outbox.
  - configurar(app) arranca ademas el publicador del outbox (publicador.py); las llamadas a
    otros microservicios estan en llamadas.py.

Uso desde la logica de negocio:
    from .comun import ErrorApi, requerir_rol, contexto, contexto_opcional
    ctx = requerir_rol("admin")          # 401 si no hay contexto, 403 si el rol no vale
    raise ErrorApi.no_encontrado("No existe el artista.")
"""
import base64
import contextvars
import hashlib
import hmac
import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


# ----------------------------------------------------------------------------------
#  Eventos de dominio (memoria 6.4, ADR-13 y ADR-17)
# ----------------------------------------------------------------------------------
def evento_dominio(origen, tipo, aggregate_id, aggregate_version, data):
    """Sobre de un evento de dominio. Se guarda en outbox_cN en la misma transaccion que el
    cambio que lo provoca; los consumidores descartan los que traen una aggregate_version vieja."""
    return {"event_uuid": str(uuid.uuid4()), "type": tipo, "version": 1,
            "occurred_at": datetime.now(timezone.utc).isoformat(), "source": origen,
            "aggregate_id": aggregate_id, "aggregate_version": aggregate_version, "data": data}


# ----------------------------------------------------------------------------------
#  Errores con el esquema Error de los YAML (Anexo B de la memoria)
# ----------------------------------------------------------------------------------
class ErrorApi(Exception):
    def __init__(self, status, code, mensaje, details=None):
        super().__init__(mensaje)
        self.status = status
        self.code = code
        self.mensaje = mensaje
        self.details = details

    @classmethod
    def datos_no_validos(cls, mensaje, details=None):
        return cls(400, "VALIDATION_ERROR", mensaje, details)

    @classmethod
    def no_autenticado(cls, mensaje="Falta la autenticación o el token no es válido."):
        return cls(401, "UNAUTHENTICATED", mensaje)

    @classmethod
    def prohibido(cls, mensaje="El rol no permite esta operación."):
        return cls(403, "FORBIDDEN", mensaje)

    @classmethod
    def no_encontrado(cls, mensaje):
        return cls(404, "NOT_FOUND", mensaje)

    @classmethod
    def conflicto(cls, mensaje, details=None):
        return cls(409, "CONFLICT", mensaje, details)

    @classmethod
    def servicio_no_disponible(cls, mensaje):
        return cls(503, "SERVICE_UNAVAILABLE", mensaje)


_CODIGOS = {400: "VALIDATION_ERROR", 401: "UNAUTHENTICATED", 403: "FORBIDDEN",
            404: "NOT_FOUND", 409: "CONFLICT", 503: "SERVICE_UNAVAILABLE"}


def _respuesta_error(status, code, mensaje, details=None):
    cuerpo = {"success": False, "code": code, "error": mensaje}
    if details:
        cuerpo["details"] = details
    return JSONResponse(status_code=status, content=cuerpo)


async def _manejar_error_api(request: Request, exc: ErrorApi):
    return _respuesta_error(exc.status, exc.code, exc.mensaje, exc.details)


async def _manejar_contencion(request: Request, exc: Exception):
    """Firestore no ha podido confirmar una transaccion por exceso de concurrencia sobre los mismos datos
    (FirebaseConnector.transaccion): no se ha guardado nada, asi que se puede reintentar."""
    respuesta = _respuesta_error(503, "SERVICE_UNAVAILABLE",
                                 "Hay muchas peticiones a la vez sobre estos datos; vuelve a intentarlo.")
    respuesta.headers["Retry-After"] = "1"
    return respuesta


async def _manejar_http(request: Request, exc: StarletteHTTPException):
    if exc.detail == "Not implemented":
        return _respuesta_error(500, "INTERNAL_ERROR", "Operación todavía no implementada.")
    if exc.detail == "Not authenticated":   # HTTPBearer sin cabecera Authorization
        return _respuesta_error(401, "UNAUTHENTICATED", "Falta la autenticación.")
    return _respuesta_error(exc.status_code, _CODIGOS.get(exc.status_code, "INTERNAL_ERROR"),
                            str(exc.detail))


async def _manejar_validacion(request: Request, exc: RequestValidationError):
    # Los YAML no usan 422: los datos no validos son un 400 VALIDATION_ERROR.
    campos = {".".join(str(p) for p in e["loc"][1:]) or "body": e["msg"] for e in exc.errors()}
    return _respuesta_error(400, "VALIDATION_ERROR", "Datos no válidos.", {"campos": campos})


# ----------------------------------------------------------------------------------
#  Contexto de seguridad {user_id, role} firmado por C8 (HS256)
# ----------------------------------------------------------------------------------
SECRETO = os.environ.get("SUBSONIC_CONTEXT_SECRET", "subsonic-desarrollo").encode()


@dataclass(frozen=True)
class Contexto:
    user_id: str
    role: str


_contexto: contextvars.ContextVar[Optional[Contexto]] = contextvars.ContextVar("contexto", default=None)
# True si la peticion trae cabecera Authorization, sea valida o no (para contexto_opcional).
_con_cabecera: contextvars.ContextVar[bool] = contextvars.ContextVar("con_cabecera", default=False)


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()


def _de_b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def crear_token(user_id: str, role: str) -> str:
    """Lo usa C8 para propagar el contexto (y token_dev.py para probar en /docs)."""
    cabecera = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    cuerpo = _b64(json.dumps({"user_id": user_id, "role": role}).encode())
    firma = hmac.new(SECRETO, f"{cabecera}.{cuerpo}".encode(), hashlib.sha256).digest()
    return f"{cabecera}.{cuerpo}.{_b64(firma)}"


def leer_token(token: str) -> Optional[Contexto]:
    try:
        cabecera, cuerpo, firma = token.split(".")
        esperada = hmac.new(SECRETO, f"{cabecera}.{cuerpo}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(esperada, _de_b64(firma)):
            return None
        datos = json.loads(_de_b64(cuerpo))
        return Contexto(user_id=str(datos["user_id"]), role=str(datos["role"]))
    except (ValueError, KeyError, TypeError):
        return None


class _MiddlewareContexto:
    """Lee la cabecera Authorization de cada peticion y deja el contexto accesible
    con contexto() durante toda la peticion."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        ctx = None
        cabecera = False
        for nombre, valor in scope.get("headers", []):
            if nombre == b"authorization":
                cabecera = True
                if valor.lower().startswith(b"bearer "):
                    ctx = leer_token(valor[7:].decode().strip())
        marca = _contexto.set(ctx)
        marca_cabecera = _con_cabecera.set(cabecera)
        try:
            await self.app(scope, receive, send)
        finally:
            _contexto.reset(marca)
            _con_cabecera.reset(marca_cabecera)


def contexto() -> Optional[Contexto]:
    """Contexto de la peticion actual, o None si no viene o no es valido."""
    return _contexto.get()


def contexto_opcional() -> Optional[Contexto]:
    """Para las rutas con autenticacion opcional: None si la peticion no trae pase (visitante),
    pero 401 si lo trae y no es valido, en vez de tratarla como anonima."""
    ctx = contexto()
    if ctx is None and _con_cabecera.get():
        raise ErrorApi.no_autenticado()
    return ctx


def requerir_rol(*roles: str) -> Contexto:
    ctx = contexto()
    if ctx is None:
        raise ErrorApi.no_autenticado()
    if roles and ctx.role not in roles:
        raise ErrorApi.prohibido()
    return ctx


def configurar(app: FastAPI):
    app.add_exception_handler(ErrorApi, _manejar_error_api)
    app.add_exception_handler(StarletteHTTPException, _manejar_http)
    app.add_exception_handler(RequestValidationError, _manejar_validacion)
    from ..dao.firebase.firebaseConnector import ContencionFirestore
    app.add_exception_handler(ContencionFirestore, _manejar_contencion)
    app.add_middleware(_MiddlewareContexto)
    # Semana 3: entrega los eventos del outbox a los consumidores si SUBSONIC_PUBLICADOR=1.
    from .publicador import instalar
    instalar(app)
