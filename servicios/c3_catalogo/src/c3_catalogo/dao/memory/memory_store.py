"""
Datos de prueba de C3 en memoria (modo demo). Son los mismos artistas y canciones
que el modo demo de Subsonic (subsonic/model/dao/memory/memory_store.py), con los
nombres de campo de c3-catalogo.yaml y el genero como identificador de /genres.
"""

GENRES = {
    "techno": {"genre_id": "techno", "description": "Techno"},
    "house": {"genre_id": "house", "description": "House"},
    "trance": {"genre_id": "trance", "description": "Trance"},
    "dnb": {"genre_id": "dnb", "description": "Drum & Bass"},
    "progressive": {"genre_id": "progressive", "description": "Progressive"},
    "ambient": {"genre_id": "ambient", "description": "Ambient"},
}

# Cada artista guarda ademas su version (ADR-17), que no sale en la API.
ARTISTS = {
    "artist_nova": {"artist_id": "artist_nova", "name": "Nova Pulse", "musicgenre": "techno",
                    "image": "https://picsum.photos/seed/nova/600/400",
                    "description": "Directo techno hipnótico desde Berlín.", "spotify_id": "",
                    "status": "active", "version": 1},
    "artist_lumen": {"artist_id": "artist_lumen", "name": "Lumen", "musicgenre": "house",
                     "image": "https://picsum.photos/seed/lumen/600/400",
                     "description": "House luminoso y melódico.", "spotify_id": "",
                     "status": "active", "version": 1},
    "artist_echo": {"artist_id": "artist_echo", "name": "Echo Drift", "musicgenre": "trance",
                    "image": "https://picsum.photos/seed/echo/600/400",
                    "description": "Trance épico para grandes escenarios.", "spotify_id": "",
                    "status": "active", "version": 1},
    "artist_vortex": {"artist_id": "artist_vortex", "name": "Vortex", "musicgenre": "dnb",
                      "image": "https://picsum.photos/seed/vortex/600/400",
                      "description": "Drum & bass potente y rompedor.", "spotify_id": "",
                      "status": "active", "version": 1},
    "artist_mirage": {"artist_id": "artist_mirage", "name": "Mirage", "musicgenre": "progressive",
                      "image": "https://picsum.photos/seed/mirage/600/400",
                      "description": "Progressive house para atardeceres.", "spotify_id": "",
                      "status": "active", "version": 1},
    "artist_solace": {"artist_id": "artist_solace", "name": "Solace", "musicgenre": "ambient",
                      "image": "https://picsum.photos/seed/solace/600/400",
                      "description": "Ambient envolvente y cinematográfico.", "spotify_id": "",
                      "status": "active", "version": 1},
}

_AUDIO = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-{}.mp3"


def _song(n, title, author, album, genre, duration, release, artist_id, audio, created_at):
    return {"song_id": f"song{n}", "artist_id": artist_id, "title": title, "author": author,
            "album": album, "musicgenre": genre, "duration": duration, "release": release,
            "preview_url": _AUDIO.format(audio), "created_at": created_at}


SONGS = {s["song_id"]: s for s in [
    _song(1, "Subsurface", "Nova Pulse", "Depths", "techno", "5:12", "2025", "artist_nova", 1, "2026-01-15"),
    _song(2, "Daybreak", "Lumen", "Sunrise EP", "house", "4:03", "2025", "artist_lumen", 2, "2026-03-22"),
    _song(3, "Skyline", "Echo Drift", "Horizon", "trance", "6:40", "2024", "artist_echo", 3, "2026-02-10"),
    _song(4, "Aurora Shift", "Nova Pulse", "Single", "techno", "3:45", "2026", "artist_nova", 4, "2026-06-20"),
    _song(5, "Binary Rain", "Vortex", "Single", "dnb", "4:12", "2026", "artist_vortex", 5, "2026-06-19"),
    _song(6, "Afterglow", "Mirage", "Single", "progressive", "5:01", "2026", "artist_mirage", 6, "2026-06-18"),
    _song(7, "Moon Circuit", "Solace", "Single", "ambient", "6:05", "2026", "artist_solace", 7, "2026-06-17"),
    _song(8, "Night Driver", "Lumen", "Single", "house", "4:59", "2026", "artist_lumen", 8, "2026-06-16"),
    _song(9, "Crystal Echo", "Nova Pulse", "Single", "techno", "5:22", "2026", "artist_nova", 9, "2026-06-15"),
    _song(10, "Neon Ritual", "Vortex", "Single", "dnb", "5:11", "2026", "artist_vortex", 1, "2026-06-14"),
]}

# Replica artist_slots: artist_id -> {slot_id: {"status", "version"}}. Se rellena con EV-04/EV-05.
ARTIST_SLOTS = {}

# outbox_c3: eventos pendientes de publicar (ADR-13).
OUTBOX = []
