"""
Cliente HTTP de la web hacia C8 (API Gateway), para el modo microservicios.

La cookie de sesion de C8 de quien hace la peticion la pone el middleware de
controller.py en el contextvar `sesion_c8`; asi los DAO la mandan sin que
cambien las firmas del Model.
"""
import contextvars

import httpx

import settings

sesion_c8 = contextvars.ContextVar("sesion_c8", default=None)
# Por peticion: {"fallo": bool}. El middleware pone un dict nuevo; si C8 no responde o da 5xx
# se marca, y la pagina avisa de que faltan datos en vez de decir "no hay nada".
estado_c8 = contextvars.ContextVar("estado_c8", default=None)
# (status, mensaje) del ultimo error que devolvio C8 en esta peticion, o None.
_ultimo_error = contextvars.ContextVar("ultimo_error_c8", default=None)


def hubo_fallo():
    estado = estado_c8.get()
    return bool(estado and estado["fallo"])

_cliente = httpx.Client(base_url=settings.get_url_c8(), timeout=5.0)


def set_cliente(cliente):
    """Cambia el cliente HTTP (las pruebas meten uno con httpx.MockTransport)."""
    global _cliente
    _cliente = cliente


def pedir(metodo, ruta, cookie=None, **kw):
    """
    Llama a C8 y devuelve (status, json). Si C8 no responde devuelve (503, None).
    Sin `cookie` usa la de la sesion actual (contextvar).
    """
    cookie = cookie or sesion_c8.get()
    headers = kw.pop("headers", {})
    if cookie:
        # La cookie va a mano: el cliente es compartido por todos los usuarios
        # de la web y no debe guardar la sesion de nadie.
        headers["Cookie"] = f"session_id={cookie}"
    estado = estado_c8.get()
    try:
        r = _cliente.request(metodo, ruta, headers=headers, **kw)
    except httpx.HTTPError:
        if estado is not None:
            estado["fallo"] = True
        _ultimo_error.set((503, "El servicio no responde. Inténtalo más tarde."))
        return 503, None
    finally:
        _cliente.cookies.clear()
    if r.status_code >= 500 and estado is not None:
        estado["fallo"] = True
    try:
        datos = r.json() if r.content else None
    except ValueError:
        datos = None
    if r.status_code >= 400:
        mensaje = datos.get("error") if isinstance(datos, dict) else None
        _ultimo_error.set((r.status_code, mensaje))
    else:
        _ultimo_error.set(None)
    return r.status_code, datos


def ultimo_error():
    """(status, mensaje) del ultimo error de C8 en esta peticion, o None si fue bien."""
    return _ultimo_error.get()


def iniciar_sesion(ruta, cuerpo):
    """POST de login a C8. Devuelve la cookie session_id que crea C8, o None."""
    try:
        r = _cliente.post(ruta, json=cuerpo)
    except httpx.HTTPError:
        return None
    finally:
        _cliente.cookies.clear()
    if r.status_code != 200:
        return None
    return r.cookies.get("session_id")


def cerrar_sesion_c8(cookie):
    """DELETE /auth/session en C8. Si C8 no responde no pasa nada."""
    if cookie:
        pedir("DELETE", "/auth/session", cookie=cookie)
