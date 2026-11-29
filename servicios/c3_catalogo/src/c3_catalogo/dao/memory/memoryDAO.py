# dao/memory/memoryDAO.py
"""DAOs de C3 con datos en memoria. Devuelven los modelos generados (DTO)."""
import copy

from ...models.artist import Artist
from ...models.genre import Genre
from ...models.song import Song
from ..interfaceArtistDAO import InterfaceArtistDAO
from ..interfaceArtistSlotDAO import InterfaceArtistSlotDAO
from ..interfaceGenreDAO import InterfaceGenreDAO
from ..interfaceOutboxDAO import InterfaceOutboxDAO
from ..interfaceSongDAO import InterfaceSongDAO
from . import memory_store as store


def _artist(datos):
    return Artist(**{k: v for k, v in datos.items() if k != "version"})


class MemoryArtistDAO(InterfaceArtistDAO):

    def get_artists(self):
        return [_artist(a) for a in store.ARTISTS.values()]

    def get_artist(self, artist_id):
        datos = store.ARTISTS.get(artist_id)
        return _artist(datos) if datos else None

    def create_artist(self, artist, evento):
        store.ARTISTS[artist.artist_id] = {**artist.model_dump(exclude={"num_songs"}), "version": 1}
        store.OUTBOX.append(evento(artist, 1))
        return 1

    def update_artist(self, artist_id, cambios, evento):
        datos = store.ARTISTS.get(artist_id)
        if datos is None:
            return None
        datos.update(cambios)
        datos["version"] += 1
        artist = _artist(datos)
        store.OUTBOX.append(evento(artist, datos["version"]))
        return artist, datos["version"]


class MemorySongDAO(InterfaceSongDAO):

    def get_songs(self):
        return [Song(**s) for s in store.SONGS.values()]

    def get_songs_by_artist(self, artist_id):
        return [Song(**s) for s in store.SONGS.values() if s["artist_id"] == artist_id]

    def get_song(self, song_id):
        datos = store.SONGS.get(song_id)
        return Song(**datos) if datos else None

    def create_song(self, song):
        store.SONGS[song.song_id] = song.model_dump(mode="json")

    def update_song(self, song_id, cambios):
        store.SONGS[song_id].update(cambios)
        return Song(**store.SONGS[song_id])

    def delete_song(self, song_id):
        store.SONGS.pop(song_id, None)


class MemoryGenreDAO(InterfaceGenreDAO):

    def get_genres(self):
        return [Genre(**g) for g in store.GENRES.values()]

    def get_genre(self, genre_id):
        datos = store.GENRES.get(genre_id)
        return Genre(**datos) if datos else None

    def create_genre(self, genre):
        store.GENRES[genre.genre_id] = genre.model_dump()


class MemoryArtistSlotDAO(InterfaceArtistSlotDAO):

    def get_slots(self, artist_id):
        return copy.deepcopy(store.ARTIST_SLOTS.get(artist_id, {}))

    def save_slot_if_newer(self, artist_id, slot_id, status, version):
        slots = store.ARTIST_SLOTS.setdefault(artist_id, {})
        if slot_id in slots and version <= slots[slot_id]["version"]:
            return False
        slots[slot_id] = {"status": status, "version": version}
        return True


class MemoryOutboxDAO(InterfaceOutboxDAO):

    def get_events(self):
        return list(store.OUTBOX)

    def get_pending(self):
        return [e for e in store.OUTBOX if not e.get("published_at")]

    def mark_published(self, event_uuid, published_at):
        for evento in store.OUTBOX:
            if evento["event_uuid"] == event_uuid:
                evento["published_at"] = published_at
