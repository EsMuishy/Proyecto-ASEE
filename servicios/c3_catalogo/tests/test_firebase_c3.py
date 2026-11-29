"""Pruebas de los DAO de Firebase de C3 con el Firestore falso (sin red ni clave de servicio)."""
import pytest

from c3_catalogo.dao.factory import set_factory
from c3_catalogo.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c3_catalogo.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


@pytest.fixture
def db():
    """Datos tal y como los guarda PI despues de migrar_firebase.py: el genero por su nombre en
    artistas y canciones, "" en vez de null y canciones con id automatico."""
    conector = ConectorFalso()
    generos = conector.coleccion("musicgenre")
    generos.document("g1").set({"id": "techno", "description": "Techno", "genre_id": "techno"})
    generos.document("g2").set({"id": "house", "description": "House", "genre_id": "house"})
    generos.document("g3").set({"id": "dnb", "description": "Drum & Bass", "genre_id": "dnb"})
    conector.coleccion("artists").document("artist_nova").set({
        "name": "Nova Pulse", "musicgenre": "Techno", "image": "", "description": "Techno desde Berlín.",
        "spotify_id": "", "status": "active", "version": 1})
    conector.coleccion("artists").document("artist_vortex").set({
        "name": "Vortex", "musicgenre": "Drum & Bass", "image": "", "description": "", "spotify_id": "",
        "status": "active", "version": 1})
    conector.coleccion("songs").document("AbC123autoId").set({
        "title": "Subsurface", "author": "Nova Pulse", "album": "Depths", "musicgenre": "Techno",
        "duration": "5:12", "price": 1.29, "rating": 4, "release": "2025", "artist_id": "artist_nova",
        "preview_url": "https://x/1.mp3", "created_at": "2026-01-15"})
    set_factory(FirebaseDAOFactory(conector))
    yield conector.db.datos
    set_factory(None)


def outbox(datos):
    return [v for k, v in datos.items() if k.startswith("outbox_c3/")]


def evento_slot(slot_id, artist_id, status, version):
    return {"event_uuid": f"{slot_id}-{version}", "type": "SlotProgramado", "version": 1,
            "occurred_at": "2026-10-20T10:00:00Z", "source": "C2", "aggregate_id": slot_id,
            "aggregate_version": version,
            "data": {"slot_id": slot_id, "event_id": "event_belgium", "artist_id": artist_id,
                     "stage_id": "stage_main", "start": "2026-11-10T22:00:00Z", "end": "2026-11-10T23:30:00Z",
                     "status": status}}


def test_lee_artistas_de_pi_con_el_genero_como_identificador(client, db):
    r = client.get("/api/v1/artists")
    assert r.status_code == 200
    vortex = next(a for a in r.json() if a["artist_id"] == "artist_vortex")
    assert vortex["musicgenre"] == "dnb" and vortex["image"] is None
    nova = client.get("/api/v1/artists/artist_nova").json()
    assert nova["musicgenre"] == "techno" and nova["num_songs"] == 1
    assert [a["artist_id"] for a in client.get("/api/v1/artists?genre=techno").json()] == ["artist_nova"]


def test_lee_canciones_y_generos_de_pi(client, db):
    [cancion] = client.get("/api/v1/songs?genre=techno").json()
    assert cancion["song_id"] == "AbC123autoId" and cancion["musicgenre"] == "techno"
    assert cancion["duration"] == "5:12" and cancion["created_at"] == "2026-01-15"
    generos = client.get("/api/v1/genres").json()
    assert [g["genre_id"] for g in generos] == ["dnb", "house", "techno"]


def test_crear_artista_guarda_el_nombre_del_genero_y_ev06_juntos(client, db):
    r = client.post("/api/v1/artists", json={"artist_id": "artist_lumen", "name": "Lumen", "musicgenre": "house"},
                    headers=ADMIN)
    assert r.status_code == 201, r.text
    assert r.json()["musicgenre"] == "house"
    guardado = db["artists/artist_lumen"]
    assert guardado["musicgenre"] == "House" and guardado["version"] == 1 and guardado["status"] == "active"
    [ev] = outbox(db)
    assert ev["type"] == "ArtistaActualizado" and ev["aggregate_version"] == 1
    assert ev["data"] == {"artist_id": "artist_lumen", "musicgenre": "house", "status": "active"}


def test_modificar_artista_sube_la_version_y_publica_ev06(client, db):
    r = client.patch("/api/v1/artists/artist_nova", json={"musicgenre": "house"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["musicgenre"] == "house"
    assert db["artists/artist_nova"]["musicgenre"] == "House" and db["artists/artist_nova"]["version"] == 2
    [ev] = outbox(db)
    assert ev["aggregate_version"] == 2 and ev["data"]["musicgenre"] == "house"


def test_cancion_nueva_toma_el_genero_del_artista(client, db):
    r = client.post("/api/v1/artists/artist_vortex/songs", json={"title": "Binary Rain", "duration": "4:12"},
                    headers=ADMIN)
    assert r.status_code == 201, r.text
    assert r.json()["musicgenre"] == "dnb" and r.json()["author"] == "Vortex"
    assert db[f"songs/{r.json()['song_id']}"]["musicgenre"] == "Drum & Bass"
    assert client.get("/api/v1/artists/artist_vortex").json()["num_songs"] == 1


def test_genero_nuevo_con_los_campos_de_pi(client, db):
    r = client.post("/api/v1/genres", json={"genre_id": "ambient", "description": "Ambient"}, headers=ADMIN)
    assert r.status_code == 201
    assert db["musicgenre/ambient"] == {"id": "ambient", "genre_id": "ambient", "description": "Ambient"}
    assert client.post("/api/v1/genres", json={"genre_id": "techno", "description": "X"},
                       headers=ADMIN).status_code == 409


def test_replica_artist_slots_ignora_versiones_viejas_y_bloquea_archivar(client, db):
    assert client.post("/api/v1/domain-events", json=evento_slot("slot1", "artist_nova", "scheduled", 2),
                       headers=PUBLICADOR).status_code == 204
    client.post("/api/v1/domain-events", json=evento_slot("slot1", "artist_nova", "cancelled", 1), headers=PUBLICADOR)
    assert db["artist_slots/artist_nova"]["slots"]["slot1"] == {"status": "scheduled", "version": 2}
    r = client.patch("/api/v1/artists/artist_nova", json={"status": "archived"}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["details"] == {"slots": ["slot1"]}
    assert outbox(db) == []


def test_outbox_pendientes_y_marcar_publicado(client, db):
    from c3_catalogo.dao.factory import get_factory
    client.patch("/api/v1/artists/artist_nova", json={"musicgenre": "house"}, headers=ADMIN)
    outbox_dao = get_factory().getOutboxDAO()
    [ev] = outbox_dao.get_pending()
    outbox_dao.mark_published(ev["event_uuid"], "2026-11-05T10:00:00+00:00")
    assert outbox_dao.get_pending() == []
    assert db[f"outbox_c3/{ev['event_uuid']}"]["published_at"] == "2026-11-05T10:00:00+00:00"
