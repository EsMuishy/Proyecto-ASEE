"""Proveedores (tag Proveedores de c8-gateway.yaml)."""
from ..apis.proveedores_api_base import BaseProveedoresApi
from .delegar import delegar


class Proveedores(BaseProveedoresApi):

    async def list_providers(self):
        return delegar("c1", "GET", "/providers")
