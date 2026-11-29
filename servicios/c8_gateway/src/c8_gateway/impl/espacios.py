"""Espacios y alquileres (tag Espacios de c8-gateway.yaml)."""
from ..apis.espacios_api_base import BaseEspaciosApi
from .delegar import cuerpo_de, delegar, seguro, sin_nulos
from .sesion import usuario, usuario_opcional


class Espacios(BaseEspaciosApi):

    async def list_spaces(self, space_type, max_size, location, max_price):
        ctx = usuario_opcional()
        return delegar("c4", "GET", "/spaces", ctx=ctx, params=sin_nulos(
            space_type=space_type, max_size=max_size, location=location, max_price=max_price))

    async def get_space(self, space_id):
        return delegar("c4", "GET", f"/spaces/{seguro(space_id)}", ctx=usuario_opcional())

    async def request_rental(self, space_id, request_rental_request):
        ctx = usuario("provider")                              # el administrador no alquila (ADR-12)
        return delegar("c4", "POST", f"/spaces/{seguro(space_id)}/rentals", ctx=ctx,
                       cuerpo=cuerpo_de(request_rental_request) or {})
