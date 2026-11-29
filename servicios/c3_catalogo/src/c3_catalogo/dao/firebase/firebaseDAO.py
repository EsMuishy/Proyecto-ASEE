# dao/firebase/firebaseDAO.py
"""
DAOs de C3 sobre Firebase. Colecciones (servicios/MODELO_DATOS.md):
  artists/{artist_id}        artistas de PI + status y version
  songs/{song_id}            canciones (las de PI tienen id automatico)
  musicgenre/{id}            generos de PI: id, description y genre_id
  artist_slots/{artist_id}   replica de las actuaciones de C2: slots = {slot_id: {status, version}}
  outbox_c3/{event_uuid}     EV-06 pendientes de publicar (ADR-13)

Generos: PI guarda en artistas y canciones el NOMBRE del genero ("Techno") y la API usa el
identificador de /genres ("techno"). Al leer se traduce el nombre al identificador; al escribir
se guarda el nombre, para que la web de PI siga mostrandolo igual.
"""
from datetime import date, datetime, timezone

from ...models.artist import Artist
from ...models.genre import Genre
from ...models.song import Song
from ..interfaceArtistDAO import InterfaceArtistDAO
from ..interfaceArtistSlotDAO import InterfaceArtistSlotDAO
from ..interfaceGenreDAO import InterfaceGenreDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceSongDAO import InterfaceSongDAO

ARTISTS = "artists"
SONGS = "songs"
GENRES = "musicgenre"
ARTIST_SLOTS = "artist_slots"
OUTBOX = "outbox_c3"


# ------------------------------------------------------------------ generos

def a_genre(doc_id, d):
    genre_id = d.get("genre_id") or d.get("id") or doc_id
    return Genre(genre_id=genre_id, description=d.get("description") or genre_id)


class Generos:
    """Traduccion nombre <-> identificador de los generos, leida una vez por operacion."""

    def __init__(self, conector):
        self._ids = {}         # nombre o id en minusculas -> genre_id
        self._nombres = {}     # genre_id -> nombre que guarda PI
        for doc in conector.coleccion(GENRES).stream():
            datos = doc.to_dict()
            genre = a_genre(doc.id, datos)
            self._nombres[genre.genre_id] = genre.description
            for clave in (datos.get("id"), genre.description, genre.genre_id):
                if clave:
                    self._ids[str(clave).strip().lower()] = genre.genre_id

    def a_id(self, valor):
        """Lo guardado (normalmente el nombre) -> identificador de /genres. Si no lo conoce, lo deja."""
        if not valor:
            return valor
        return self._ids.get(str(valor).strip().lower(), valor)

    def a_nombre(self, genre_id):
        return self._nombres.get(genre_id, genre_id)


# ------------------------------------------------------------------ conversiones

def _texto(valor):
    return str(valor) if valor not in (None, "") else None


def a_artist(artist_id, d, generos):
    """Documento de artists -> Artist. Los de PI tienen "" en vez de null."""
    estado = d.get("status") if d.get("status") in ("active", "archived") else "active"
    return Artist(artist_id=artist_id, name=d.get("name") or "", musicgenre=generos.a_id(d.get("musicgenre")) or "",
                  description=_texto(d.get("description")), image=_texto(d.get("image")),
                  spotify_id=_texto(d.get("spotify_id")), status=estado)


def _duracion(valor):
    """PI guarda "5:12"; si hay un numero de segundos se pasa a mm:ss."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return f"{int(valor) // 60}:{int(valor) % 60:02d}" if valor > 0 else None
    texto = _texto(valor)
    if texto is None:
        return None
    minutos, _, segundos = texto.partition(":")
    if minutos.isdigit() and segundos.isdigit() and len(minutos) <= 2 and len(segundos) == 2 and int(segundos) < 60:
        return texto
    return None


def _fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def a_song(song_id, d, generos):
    """Documento de songs -> Song. PI guarda ademas price y rating, que la API no usa."""
    return Song(song_id=song_id, artist_id=d.get("artist_id") or "", title=d.get("title") or "",
                author=_texto(d.get("author")), album=_texto(d.get("album")),
                musicgenre=generos.a_id(d.get("musicgenre")) or None, duration=_duracion(d.get("duration")),
                release=_texto(d.get("release")), preview_url=_texto(d.get("preview_url")),
                created_at=_fecha(d.get("created_at")))


def _para_guardar(datos, generos):
    """Antes de escribir: el genero se guarda con su nombre, como en PI."""
    if datos.get("musicgenre"):
        datos = {**datos, "musicgenre": generos.a_nombre(datos["musicgenre"])}
    return datos


# ------------------------------------------------------------------ DAOs

class _ConGeneros:
    """Los generos se leen como mucho una vez por DAO (cada operacion pide su DAO a la factoria)."""

    def __init__(self, conector):
        self.conector = conector
        self._generos = None

    @property
    def generos(self):
        if self._generos is None:
            self._generos = Generos(self.conector)
        return self._generos


class FirebaseArtistDAO(_ConGeneros, InterfaceArtistDAO):

    def _ref(self, artist_id):
        return self.conector.coleccion(ARTISTS).document(artist_id)

    def _guardar_evento(self, transaccion, evento):
        transaccion.set(self.conector.coleccion(OUTBOX).document(evento["event_uuid"]), evento)

    def get_artists(self):
        return [a_artist(doc.id, doc.to_dict(), self.generos) for doc in self.conector.coleccion(ARTISTS).stream()]

    def get_artist(self, artist_id):
        doc = self._ref(artist_id).get()
        return a_artist(doc.id, doc.to_dict(), self.generos) if doc.exists else None

    def create_artist(self, artist, evento):
        datos = _para_guardar(artist.model_dump(mode="json", exclude={"num_songs", "artist_id"}), self.generos)

        def alta(transaccion):
            transaccion.create(self._ref(artist.artist_id), {**datos, "version": 1})
            self._guardar_evento(transaccion, evento(artist, 1))
            return 1
        return self.conector.transaccion(alta)

    def update_artist(self, artist_id, cambios, evento):
        generos = self.generos

        def cambio(transaccion):
            ref = self._ref(artist_id)
            doc = ref.get(transaction=transaccion)
            if not doc.exists:
                return None
            datos = doc.to_dict()
            nuevos = {**_para_guardar(cambios, generos), "version": (datos.get("version") or 1) + 1}
            transaccion.update(ref, nuevos)
            artist = a_artist(artist_id, {**datos, **nuevos}, generos)
            self._guardar_evento(transaccion, evento(artist, nuevos["version"]))
            return artist, nuevos["version"]
        return self.conector.transaccion(cambio)


class FirebaseSongDAO(_ConGeneros, InterfaceSongDAO):

    def _ref(self, song_id):
        return self.conector.coleccion(SONGS).document(song_id)

    def get_songs(self):
        return [a_song(doc.id, doc.to_dict(), self.generos) for doc in self.conector.coleccion(SONGS).stream()]

    def get_songs_by_artist(self, artist_id):
        consulta = self.conector.coleccion(SONGS).where("artist_id", "==", artist_id)
        return [a_song(doc.id, doc.to_dict(), self.generos) for doc in consulta.stream()]

    def get_song(self, song_id):
        doc = self._ref(song_id).get()
        return a_song(doc.id, doc.to_dict(), self.generos) if doc.exists else None

    def create_song(self, song):
        datos = _para_guardar(song.model_dump(mode="json", exclude={"song_id"}), self.generos)
        self._ref(song.song_id).create(datos)

    def update_song(self, song_id, cambios):
        self._ref(song_id).update(cambios)
        return self.get_song(song_id)

    def delete_song(self, song_id):
        self._ref(song_id).delete()


class FirebaseGenreDAO(InterfaceGenreDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_genres(self):
        return [a_genre(doc.id, doc.to_dict()) for doc in self.conector.coleccion(GENRES).stream()]

    def get_genre(self, genre_id):
        return next((g for g in self.get_genres() if g.genre_id == genre_id), None)

    def create_genre(self, genre):
        # Mismos campos que los generos de PI (id, description) + genre_id de la API.
        self.conector.coleccion(GENRES).document(genre.genre_id).create(
            {"id": genre.genre_id, "genre_id": genre.genre_id, "description": genre.description})


class FirebaseArtistSlotDAO(InterfaceArtistSlotDAO):

    def __init__(self, conector):
        self.conector = conector

    def _ref(self, artist_id):
        return self.conector.coleccion(ARTIST_SLOTS).document(artist_id)

    def get_slots(self, artist_id):
        doc = self._ref(artist_id).get()
        return dict((doc.to_dict() or {}).get("slots") or {}) if doc.exists else {}

    def save_slot_if_newer(self, artist_id, slot_id, status, version):
        def guardar(transaccion):
            ref = self._ref(artist_id)
            doc = ref.get(transaction=transaccion)
            slots = dict((doc.to_dict() or {}).get("slots") or {}) if doc.exists else {}
            guardado = slots.get(slot_id)
            if guardado is not None and version <= guardado.get("version", 0):
                return False
            slots[slot_id] = {"status": status, "version": version}
            transaccion.set(ref, {"slots": slots, "updated_at": datetime.now(timezone.utc).isoformat()})
            return True
        return self.conector.transaccion(guardar)


class FirebaseOutboxDAO(InterfaceOutboxDAO):

    def __init__(self, conector):
        self.conector = conector

    def get_events(self):
        eventos = [doc.to_dict() for doc in self.conector.coleccion(OUTBOX).stream()]
        return sorted(eventos, key=lambda e: e["occurred_at"])

    def get_pending(self):
        # Firestore no permite buscar "sin el campo published_at": se filtra aqui (el outbox es pequeño).
        return [e for e in self.get_events() if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        self.conector.coleccion(OUTBOX).document(event_uuid).update({"published_at": published_at})
