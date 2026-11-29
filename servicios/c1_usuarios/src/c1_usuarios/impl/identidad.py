"""
Verificacion del ID token de Firebase, alta automatica de usuarios (RN-C1-01) y claim 'role'
de Firebase Authentication (I-16, ADR-15).

Con SUBSONIC_MODE=memory se aceptan los tokens demo-client, demo-provider y demo-admin, igual
que los botones de acceso demo de Subsonic. Con SUBSONIC_MODE=firebase, solo ID tokens reales.
"""
from datetime import datetime, timedelta, timezone

from ..dao.factory import get_factory
from ..dao.interfaceAuthDAO import TokenNoValido
from ..models.user import User
from .comun import ErrorApi
from .eventos import evento


def verificar_id_token(id_token):
    """Devuelve {"uid", "email", "name"}: 401 si el token no vale, 503 si Firebase no responde."""
    try:
        return get_factory().getAuthDAO().verify_id_token(id_token)
    except TokenNoValido:
        raise ErrorApi.no_autenticado("El ID token no es válido o ha caducado.")
    except Exception:
        raise ErrorApi.servicio_no_disponible("No se ha podido verificar el token con Firebase Authentication.")


def fijar_claim(user, revocar=False):
    """Paso 2 de RN-C1-05: claim 'role' en Firebase Authentication. Si no responde, el cambio ya
    esta guardado: se marca como pendiente y se reintenta mas tarde (es idempotente)."""
    try:
        get_factory().getAuthDAO().set_role(user.user_id, user.role.value, revocar)
    except Exception:
        get_factory().getUserDAO().set_claim_pending(user.user_id, True)
        return False
    return True


def reintentar_claims():
    """Vuelve a intentar los claims que quedaron pendientes. Devuelve cuantos se han fijado."""
    dao = get_factory().getUserDAO()
    fijados = 0
    for user in dao.get_claims_pending():
        try:
            get_factory().getAuthDAO().set_role(user.user_id, user.role.value, revocar=True)
        except Exception:
            continue
        dao.set_claim_pending(user.user_id, False)
        fijados += 1
    return fijados


def identidad(id_token):
    """Verifica el token y da de alta al usuario con rol client si no existe (EV-01 y claim).
    Devuelve (User, nuevo, caducidad de la sesion)."""
    datos = verificar_id_token(id_token)
    nuevo = User(user_id=datos["uid"], email=datos["email"], name=datos["name"] or None, role="client",
                 recommendations_opt_in=False, created_at=datetime.now(timezone.utc), version=1)
    user, creado = get_factory().getUserDAO().create_user_if_absent(
        nuevo, evento("UsuarioRegistrado", nuevo, {"user_id": nuevo.user_id, "role": "client"}))
    if creado:
        fijar_claim(user)
    else:
        reintentar_claims()   # por si el claim de algun usuario quedo pendiente
    return user, creado, datetime.now(timezone.utc) + timedelta(hours=1)
