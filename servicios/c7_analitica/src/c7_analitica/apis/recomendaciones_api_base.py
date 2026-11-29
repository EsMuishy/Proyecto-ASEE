# coding: utf-8

from typing import ClassVar, Dict, List, Tuple  # noqa: F401

from pydantic import Field, StrictStr
from typing import List, Optional
from typing_extensions import Annotated
from c7_analitica.models.artist_recommendation import ArtistRecommendation
from c7_analitica.models.error import Error
from c7_analitica.models.personal_recommendations import PersonalRecommendations
from c7_analitica.security_api import get_token_bearerAuth

class BaseRecomendacionesApi:
    subclasses: ClassVar[Tuple] = ()

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        BaseRecomendacionesApi.subclasses = BaseRecomendacionesApi.subclasses + (cls,)
    async def recommend_artists(
        self,
        artist_id: Annotated[StrictStr, Field(description="Artista de referencia (C3).")],
        limit: Annotated[Optional[Annotated[int, Field(le=20, strict=True, ge=1)]], Field(description="Máximo de recomendaciones.")],
    ) -> List[ArtistRecommendation]:
        """Primero artistas del mismo género y, si faltan, los que comparten evento (RN-C7-04). C8 la invoca en la interacción I-13.  **Comunicación síncrona de tipo consulta** con otros componentes (I-12):  - C7 → C3 · &#x60;GET /artists/{artist_id}&#x60;: género del artista (404 si no existe) y, con &#x60;GET /artists?genre&#x3D;…&#x60;, los artistas activos del mismo género. - C7 → C2 · &#x60;GET /artists/{artist_id}/slots&#x60;: actuaciones del artista, para encontrar los que comparten evento con él. - C7 → C3 · &#x60;GET /artists?ids&#x3D;…&#x60;: nombre e imagen de los recomendados, en una sola llamada.  Si C3 no responde se devuelve 503. Si solo falla C2 se devuelven las recomendaciones por género, sin las de evento compartido (degradación parcial)."""
        ...


    async def recommend_for_me(
        self,
        limit: Annotated[Optional[Annotated[int, Field(le=20, strict=True, ge=1)]], Field(description="Máximo por tipo.")],
    ) -> PersonalRecommendations:
        """Basadas en la afinidad por género calculada a partir de las compras del usuario (&#x60;user_affinity&#x60;). Solo se personalizan si el usuario dio su consentimiento (&#x60;recommendations_opt_in&#x60; en C1); sin consentimiento se devuelven recomendaciones genéricas (RN-C7-05). C8 la invoca en la interacción I-13. No requiere comunicación con otros componentes.  **Roles permitidos:** client."""
        ...
