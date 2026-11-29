# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictBool, StrictStr
from typing import Any, List, Optional
from typing_extensions import Annotated
from c6_merchandising.models.adjust_stock_request import AdjustStockRequest
from c6_merchandising.models.error import Error
from c6_merchandising.models.merch_category import MerchCategory
from c6_merchandising.models.merch_create import MerchCreate
from c6_merchandising.models.merch_item import MerchItem
from c6_merchandising.models.merch_update import MerchUpdate
from c6_merchandising.security_api import get_token_bearerAuth

class BaseProductosApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseProductosApi.subclasses = BaseProductosApi.subclasses + (cls,)
    async def adjust_stock(
        self,
        merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")],
        adjust_stock_request: AdjustStockRequest,
    ) -> MerchItem:
        """Suma (reposición) o resta (merma) unidades. Si el stock llega a 0 se publica EV-14. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def create_merch(
        self,
        merch_create: MerchCreate,
    ) -> MerchItem:
        """Da de alta un producto con su stock inicial. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def delete_merch(
        self,
        merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")],
    ) -> None:
        """Elimina un producto de la tienda. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...


    async def get_merch(
        self,
        merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")],
    ) -> MerchItem:
        """Devuelve un producto a partir de su identificador. No requiere comunicación con otros componentes."""
        ...


    async def list_merch(
        self,
        category: Annotated[Optional[MerchCategory], Field(description="Filtra por categoría.")],
        in_stock: Annotated[Optional[StrictBool], Field(description="Solo productos con stock.")],
        limit: Annotated[Optional[Annotated[int, Field(le=100, strict=True, ge=1)]], Field(description="Número máximo de resultados.")],
        offset: Annotated[Optional[Annotated[int, Field(strict=True, ge=0)]], Field(description="Número de resultados a saltar (paginación).")],
    ) -> List[MerchItem]:
        """Devuelve los productos de la tienda oficial, con la opción de filtrar por categoría. No requiere comunicación con otros componentes."""
        ...


    async def update_merch(
        self,
        merch_id: Annotated[StrictStr, Field(description="Identificador del producto.")],
        merch_update: MerchUpdate,
    ) -> MerchItem:
        """Modifica los datos de un producto. El stock se cambia con &#x60;POST /merch/{merch_id}/stock&#x60;. No requiere comunicación con otros componentes.  **Roles permitidos:** admin."""
        ...
