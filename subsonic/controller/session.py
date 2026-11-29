"""
Gestion de sesiones del API Gateway (componente C8).

Las sesiones se guardan en memoria del servidor: { token_aleatorio: datos_de_sesion }.
La cookie 'session_id' solo lleva el token aleatorio (no el id del usuario), asi nadie
puede hacerse pasar por otro cambiando la cookie. Al reiniciar el servidor se pierden.

Lo usan tanto las paginas HTML (controller.py) como la API JSON (api_v1.py).
"""
import secrets
from datetime import datetime

from fastapi import Request, Response

sessions = {}
SESSION_SECONDS = 3600


def create_session(response: Response, session: dict):
    sid = secrets.token_urlsafe(32)
    sessions[sid] = session
    response.set_cookie(key="session_id", value=sid, httponly=True,
                        samesite="lax", max_age=SESSION_SECONDS)
    return sid


def get_session(request: Request):
    """Devuelve la sesion activa y no expirada, o None."""
    sid = request.cookies.get("session_id")
    if not sid or sid not in sessions:
        return None
    sess = sessions[sid]
    try:
        if int(sess.get("exp", 0)) < int(datetime.now().timestamp()):
            del sessions[sid]
            return None
    except (TypeError, ValueError):
        pass
    return sess


def destroy_session(request: Request, response: Response):
    sess = sessions.pop(request.cookies.get("session_id"), None)
    if sess and sess.get("c8_session_id"):
        # Modo microservicios: cerrar tambien la sesion de C8.
        from model.dao.microservicios.cliente import cerrar_sesion_c8
        cerrar_sesion_c8(sess["c8_session_id"])
    response.delete_cookie("session_id")


def has_role(session, *roles):
    return session is not None and session.get("role") in roles


def demo_session(model, role):
    """Datos de sesion para el acceso de prueba (demo_client / demo_provider / demo_admin)."""
    if model.mode == "microservicios":
        # El usuario demo lo da C8 (POST /auth/demo-session); su cookie va en la sesion.
        sess = model.userDAO.demo_login(role)
        if not sess:
            raise RuntimeError("C8 no ha dado la sesion demo (¿esta arrancado?)")
        return sess
    user = model.ensure_demo_user(role)
    return {
        "id_user": "demo_" + role,
        "email_user": user.get("email") or f"{role}@subsonic.test",
        "name": user.get("name") or f"{role.capitalize()} Demo",
        "role": role,
        "exp": int(datetime.now().timestamp()) + SESSION_SECONDS,
    }
