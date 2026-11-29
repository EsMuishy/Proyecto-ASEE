"""Administracion (tag Administracion de c8-gateway.yaml): usuarios, resoluciones y estadisticas."""
from ..apis.administracin_api_base import BaseAdministracinApi
from .delegar import cuerpo_de, delegar, seguro
from .sesion import usuario


class Administracion(BaseAdministracinApi):

    async def admin_list_users(self):
        return delegar("c1", "GET", "/users", ctx=usuario("admin"))

    async def admin_list_cancellations(self):
        return delegar("c5", "GET", "/cancellations", ctx=usuario("admin"))

    async def admin_resolve_cancellation(self, ticket_id, resolution):
        return delegar("c5", "POST", f"/tickets/{seguro(ticket_id)}/cancellation/resolution",
                       ctx=usuario("admin"), cuerpo=cuerpo_de(resolution))

    async def admin_list_rentals(self):
        return delegar("c4", "GET", "/rentals", ctx=usuario("admin"), params={"status": "pending"})

    async def admin_resolve_rental(self, rental_id, resolution):
        return delegar("c4", "POST", f"/rentals/{seguro(rental_id)}/resolution",
                       ctx=usuario("admin"), cuerpo=cuerpo_de(resolution))

    async def get_stats(self):
        """I-13: C7 GET /stats/summary."""
        return delegar("c7", "GET", "/stats/summary", ctx=usuario("admin"))
