"""Perfil del usuario autenticado: datos, foto y metodos de pago (tag Perfil de c1-usuarios.yaml)."""
import re
import uuid

from ..apis.perfil_api_base import BasePerfilApi
from ..dao.factory import get_factory
from ..models.payment_method import PaymentMethod
from .comun import ErrorApi, requerir_rol
from .eventos import evento

TODOS = ("client", "provider", "admin")
CAMPOS_PROVEEDOR = ("service_type", "service_description")
# La pasarela de pago esta fuera del alcance (memoria 1.3): la simulamos. Sus tokens tienen la
# forma tok_<marca>_<ultimos4>.
TOKEN_PASARELA = re.compile(r"^tok_(visa|mastercard|amex)_(\d{4})$")
# Foto de perfil: JPEG, PNG o WebP de como maximo 2 MB. El tipo se comprueba por el contenido
# (los primeros bytes del fichero), no por lo que diga el navegador.
MAX_FOTO = 2 * 1024 * 1024
FIRMAS = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"))


def tipo_imagen(contenido):
    """Tipo MIME de la imagen o None si no es JPEG, PNG ni WebP."""
    for firma, tipo in FIRMAS:
        if contenido.startswith(firma):
            return tipo
    if contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "image/webp"
    return None


def _usuario_actual(*roles):
    ctx = requerir_rol(*roles)
    user = get_factory().getUserDAO().get_user(ctx.user_id)
    if user is None:
        raise ErrorApi.no_autenticado("El usuario del contexto de seguridad no existe.")
    return user


def _buscar_metodo(metodos, payment_method_id):
    for pm in metodos:
        if pm.payment_method_id == payment_method_id:
            return pm
    raise ErrorApi.no_encontrado("No existe ese método de pago.")


class Perfil(BasePerfilApi):

    async def get_my_profile(self):
        return _usuario_actual(*TODOS)

    async def update_my_profile(self, user_update):
        user = _usuario_actual(*TODOS)
        cambios = user_update.model_dump(exclude_unset=True, mode="json")
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        prohibidos = [c for c in CAMPOS_PROVEEDOR if c in cambios]
        if prohibidos and user.role.value != "provider":
            raise ErrorApi.datos_no_validos("Los campos de servicio solo los puede indicar un proveedor.",
                                            {"campos": {c: "Solo proveedores." for c in prohibidos}})
        opt_in_cambia = ("recommendations_opt_in" in cambios
                         and cambios["recommendations_opt_in"] != bool(user.recommendations_opt_in))
        # RN-C1-06: si cambia el consentimiento, EV-16 en la misma transaccion que el cambio.
        privacidad = (lambda u: evento("PreferenciasPrivacidadCambiadas", u, {
            "user_id": u.user_id, "recommendations_opt_in": u.recommendations_opt_in})) if opt_in_cambia else None
        return get_factory().getUserDAO().update_user(user.user_id, cambios, privacidad)

    async def upload_my_photo(self, file):
        user = _usuario_actual(*TODOS)
        contenido = await file.read(MAX_FOTO + 1)
        if len(contenido) > MAX_FOTO:
            raise ErrorApi.datos_no_validos("La foto no puede ocupar más de 2 MB.")
        tipo = tipo_imagen(contenido)
        if tipo is None:
            raise ErrorApi.datos_no_validos("La foto tiene que ser una imagen JPEG, PNG o WebP.")
        try:
            url = get_factory().getPhotoDAO().save_photo(user.user_id, contenido, tipo)
        except Exception:
            raise ErrorApi.servicio_no_disponible("No se ha podido guardar la foto en Firebase Storage.")
        return get_factory().getUserDAO().update_user(user.user_id, {"photo_url": url})

    async def delete_my_photo(self):
        user = _usuario_actual(*TODOS)
        try:
            get_factory().getPhotoDAO().delete_photo(user.user_id)
        except Exception:
            raise ErrorApi.servicio_no_disponible("No se ha podido borrar la foto de Firebase Storage.")
        if user.photo_url:
            get_factory().getUserDAO().update_user(user.user_id, {"photo_url": None})

    async def list_my_payment_methods(self):
        user = _usuario_actual("client")
        return get_factory().getPaymentMethodDAO().get_payment_methods(user.user_id)

    async def add_my_payment_method(self, payment_method_create):
        user = _usuario_actual("client")
        if payment_method_create.type != "card":
            raise ErrorApi.datos_no_validos("Solo se admiten tarjetas (type: card).")
        token = TOKEN_PASARELA.match(payment_method_create.provider_token)
        if token is None:
            raise ErrorApi.datos_no_validos("La pasarela de pago ha rechazado el token.")
        dao = get_factory().getPaymentMethodDAO()
        metodos = dao.get_payment_methods(user.user_id)
        predeterminado = bool(payment_method_create.set_default) or not metodos
        nuevo = PaymentMethod(payment_method_id=f"pm_{uuid.uuid4().hex[:8]}", type="card",
                              brand=token.group(1), last4=token.group(2),
                              holder=(user.name or "").upper() or None, is_default=predeterminado)
        if predeterminado:
            for pm in metodos:
                pm.is_default = False
        dao.save_payment_methods(user.user_id, metodos + [nuevo])
        return nuevo

    async def delete_my_payment_method(self, payment_method_id):
        user = _usuario_actual("client")
        dao = get_factory().getPaymentMethodDAO()
        metodos = dao.get_payment_methods(user.user_id)
        borrar = _buscar_metodo(metodos, payment_method_id)
        # Si era el predeterminado, ninguno queda marcado como tal.
        dao.save_payment_methods(user.user_id, [pm for pm in metodos if pm is not borrar])

    async def set_default_payment_method(self, payment_method_id, set_default_payment_method_request):
        user = _usuario_actual("client")
        dao = get_factory().getPaymentMethodDAO()
        metodos = dao.get_payment_methods(user.user_id)
        elegido = _buscar_metodo(metodos, payment_method_id)
        for pm in metodos:
            if set_default_payment_method_request.is_default:
                pm.is_default = pm is elegido
            elif pm is elegido:
                pm.is_default = False
        dao.save_payment_methods(user.user_id, metodos)
        return elegido
