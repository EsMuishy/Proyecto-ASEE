"""Mi cuenta (tag Mi cuenta de c8-gateway.yaml): perfil y lo que ha hecho cada usuario."""
from ..apis.mi_cuenta_api_base import BaseMiCuentaApi
from .delegar import cuerpo_de, delegar
from .sesion import usuario

TODOS = ("client", "provider", "admin")


class MiCuenta(BaseMiCuentaApi):

    async def get_me(self):
        return delegar("c1", "GET", "/users/me", ctx=usuario(*TODOS))

    async def update_me(self, user_update):
        return delegar("c1", "PATCH", "/users/me", ctx=usuario(*TODOS), cuerpo=cuerpo_de(user_update))

    async def get_my_tickets(self):
        return delegar("c5", "GET", "/tickets/me", ctx=usuario("client"))

    async def get_my_orders(self):
        return delegar("c6", "GET", "/orders/me", ctx=usuario("client"))

    async def get_my_rentals(self):
        return delegar("c4", "GET", "/rentals/me", ctx=usuario("provider"))
