"""GET /providers: directorio publico de proveedores (RN-C1-04)."""
from ..apis.proveedores_api_base import BaseProveedoresApi
from ..dao.factory import get_factory
from ..models.provider_public import ProviderPublic


class Proveedores(BaseProveedoresApi):

    async def list_providers(self, service_type, limit, offset):
        proveedores = [u for u in get_factory().getUserDAO().get_users() if u.role.value == "provider"]
        if service_type:
            tipo = getattr(service_type, "value", service_type)
            proveedores = [u for u in proveedores if u.service_type == tipo]
        proveedores.sort(key=lambda u: (u.name or "").lower())
        inicio = offset or 0
        # Solo nombre, tipo y descripcion del servicio (y la foto): nunca email ni direccion.
        return [ProviderPublic(user_id=u.user_id, name=u.name or "", service_type=u.service_type or None,
                               service_description=u.service_description, photo_url=u.photo_url)
                for u in proveedores[inicio:inicio + (limit or 50)]]
