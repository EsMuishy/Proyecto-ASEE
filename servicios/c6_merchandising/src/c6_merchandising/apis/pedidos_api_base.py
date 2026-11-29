# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c6_merchandising.models.error import Error
from c6_merchandising.models.order import Order
from c6_merchandising.models.order_create import OrderCreate
from c6_merchandising.security_api import get_token_bearerAuth

class BasePedidosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BasePedidosApi.subclasses = BasePedidosApi.subclasses + (cls,)
    async def create_order(
        self,
        order_create: OrderCreate,
    ) -> Order:
        """C8 la invoca en la interacción I-11. Solo clientes (RN-C6-03), según el rol del contexto de seguridad (ADR-11), y con al menos una unidad (RN-C6-01). El pedido, el descuento de stock y EV-13 (y EV-14 si el stock llega a 0) se escriben en la misma transacción (RN-C6-02); si no hay stock suficiente responde 409 y no se escribe nada. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def get_order(
        self,
        order_id: Annotated[StrictStr, Field(description="Identificador del pedido.")],
    ) -> Order:
        """Solo el propietario o un administrador. No requiere comunicación con otros componentes.  **Roles permitidos:** client, admin."""
        ...


    async def list_my_orders(
        self,
    ) -> List[Order]:
        """Devuelve los pedidos del cliente autenticado. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...


    async def list_orders(
        self,
        merch_id: Annotated[Optional[StrictStr], Field(description="Producto.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[Order]:
        """Devuelve todos los pedidos de la tienda. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
