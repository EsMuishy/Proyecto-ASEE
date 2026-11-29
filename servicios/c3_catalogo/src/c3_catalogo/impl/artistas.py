"""Logica de negocio de los artistas de C3 (tag Artistas de c3-catalogo.yaml)."""
import re
import uuid

from ..apis.artistas_api_base import BaseArtistasApi
from ..dao.factory import get_factory
from ..models.artist import Artist
from .comun import ErrorApi, evento_dominio, requerir_rol

ESTADOS_ACTIVOS = ("scheduled", "confirmed")   # actuaciones que impiden archivar (RN-C3-02)


def artista_actualizado(artist, version):
    """EV-06 ArtistaActualizado. El DAO lo guarda en outbox_c3 en la misma transaccion que el
    cambio (ADR-13)."""
    return evento_dominio("C3", "ArtistaActualizado", artist.artist_id, version, {
        "artist_id": artist.artist_id, "musicgenre": artist.musicgenre,
        "status": artist.status.value if artist.status else "active"})


def comprobar_genero(genre_id):
    if get_factory().getGenreDAO().get_genre(genre_id) is None:
        raise ErrorApi.datos_no_validos(f"El género '{genre_id}' no existe.",
                                        {"campos": {"musicgenre": "Debe ser un identificador de /genres."}})


def con_num_songs(artist):
    artist.num_songs = len(get_factory().getSongDAO().get_songs_by_artist(artist.artist_id))
    return artist


class Artistas(BaseArtistasApi):

    async def list_artists(self, genre, q, ids, limit, offset):
        artistas = [a for a in get_factory().getArtistDAO().get_artists() if a.status.value == "active"]
        if genre:
            artistas = [a for a in artistas if a.musicgenre == genre]
        if q:
            artistas = [a for a in artistas if q.lower() in a.name.lower()]
        if ids:
            # Admite ?ids=a,b (como dice el YAML) y tambien ?ids=a&ids=b
            buscados = {i for valor in ids for i in valor.split(",") if i}
            if len(buscados) > 100:
                raise ErrorApi.datos_no_validos("Como máximo 100 identificadores en ids.")
            artistas = [a for a in artistas if a.artist_id in buscados]
        artistas.sort(key=lambda a: a.name.lower())
        inicio = offset or 0
        return [con_num_songs(a) for a in artistas[inicio:inicio + (limit or 50)]]

    async def get_artist(self, artist_id):
        artist = get_factory().getArtistDAO().get_artist(artist_id)
        if artist is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        return con_num_songs(artist)

    async def create_artist(self, artist_create):
        requerir_rol("admin")
        dao = get_factory().getArtistDAO()
        comprobar_genero(artist_create.musicgenre)
        artist_id = artist_create.artist_id or self._nuevo_id(artist_create.name)
        if dao.get_artist(artist_id) is not None:
            raise ErrorApi.conflicto("Ya existe un artista con ese id.")
        artist = Artist(**artist_create.model_dump(exclude={"artist_id"}),
                        artist_id=artist_id, status="active")
        dao.create_artist(artist, artista_actualizado)
        artist.num_songs = 0
        return artist

    async def update_artist(self, artist_id, artist_update):
        requerir_rol("admin")
        cambios = artist_update.model_dump(exclude_unset=True, mode="json")
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        dao = get_factory().getArtistDAO()
        if dao.get_artist(artist_id) is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        if "musicgenre" in cambios:
            comprobar_genero(cambios["musicgenre"])
        if cambios.get("status") == "archived":
            slots = get_factory().getArtistSlotDAO().get_slots(artist_id)
            activos = sorted(s for s, info in slots.items() if info["status"] in ESTADOS_ACTIVOS)
            if activos:
                raise ErrorApi.conflicto("El artista tiene actuaciones activas y no se puede archivar (RN-C3-02).",
                                         {"slots": activos})
        resultado = dao.update_artist(artist_id, cambios, artista_actualizado)
        if resultado is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        return con_num_songs(resultado[0])

    @staticmethod
    def _nuevo_id(nombre):
        base = re.sub(r"[^a-z0-9]+", "_", nombre.lower()).strip("_") or "artista"
        return f"artist_{base}_{uuid.uuid4().hex[:4]}"
