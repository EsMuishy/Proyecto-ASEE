# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr, field_validator
from typing import List, Optional
from typing_extensions import Annotated
from c7_analitica.models.error import Error
from c7_analitica.models.event_stats import EventStats
from c7_analitica.models.product_stats import ProductStats
from c7_analitica.models.stats_summary import StatsSummary
from c7_analitica.security_api import get_token_bearerAuth

class BaseEstadsticasApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseEstadsticasApi.subclasses = BaseEstadsticasApi.subclasses + (cls,)
    async def get_event_stats(
        self,
        event_id: Annotated[StrictStr, Field(description="Evento (C2).")],
        granularity: Annotated[Optional[StrictStr], Field(description="Agrupación de la serie temporal de ventas.")],
    ) -> EventStats:
        """Devuelve las métricas de venta y ocupación de un evento. Se calculan a partir de los eventos de dominio recibidos, sin consultar a otros componentes. No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
        ...


    async def get_merch_stats(
        self,
    ) -> List[ProductStats]:
        """Devuelve las unidades vendidas y los ingresos de cada producto. Se calculan a partir de los eventos de dominio recibidos. No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
        ...


    async def get_stats_summary(
        self,
        event_id: Annotated[Optional[StrictStr], Field(description="Limita el resumen a un evento.")],
    ) -> StatsSummary:
        """Ingresos, entradas vendidas, ocupación de espacios, merch y usuarios por rol. Son agregados, sin datos personales (RN-C7-06). No requiere comunicación con otros componentes.  **Roles permitidos:** admin (matriz de permisos de la memoria, sección 7.3). C8 la invoca en la interacción I-13."""
        ...
