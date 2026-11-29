"""Artistas (tag Catalogo de c8-gateway.yaml)."""
from ..apis.catlogo_api_base import BaseCatlogoApi
from . import llamadas
from .comun import ErrorApi
from .delegar import delegar, respuesta, seguro

LIMITE = 100          # maximo de C3 por pagina


class Catalogo(BaseCatlogoApi):

    async def list_artists(self):
        return delegar("c3", "GET", "/artists", params={"limit": LIMITE})

    async def get_artist_detail(self, artist_id):
        """C3 (artista y canciones) + C7 (recomendaciones). Si C7 no responde, el artista sale sin
        recomendaciones en vez de dar 503."""
        estado, artista = llamadas.reenviar("c3", "GET", f"/artists/{seguro(artist_id)}")
        if estado != 200:
            return respuesta(estado, artista)
        estado, canciones = llamadas.reenviar("c3", "GET", f"/artists/{seguro(artist_id)}/songs")
        if estado != 200:
            raise ErrorApi.servicio_no_disponible(f"C3 Catálogo ha respondido {estado}.")
        try:
            estado, recomendaciones = llamadas.reenviar("c7", "GET", f"/recommendations/artists/{seguro(artist_id)}")
        except ErrorApi:
            estado, recomendaciones = 503, None
        return {"artist": artista, "songs": canciones, "recommendations": recomendaciones if estado == 200 else []}
