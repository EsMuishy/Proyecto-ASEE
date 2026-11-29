"""Pruebas de la logica de negocio de C3 (las nuestras; las test_*_api.py las genera el generador)."""
from c3_catalogo.impl.comun import crear_token

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
CLIENTE = {"Authorization": f"Bearer {crear_token('u_cliente', 'client')}"}
C2 = {"Authorization": f"Bearer {crear_token('c2', 'service')}"}
# Los eventos de dominio solo los entrega el publicador del outbox (pase con rol `publicador`).
PUBLICADOR = {"Authorization": f"Bearer {crear_token('publicador', 'publicador')}"}


def evento_slot(tipo, slot_id, artist_id, status, version, previous=None):
    data = {"slot_id": slot_id, "event_id": "event_2026", "artist_id": artist_id, "stage_id": "stage_main",
            "start": "2026-07-10T22:00:00Z", "end": "2026-07-10T23:30:00Z", "status": status}
    if previous:
        data["previous_artist_id"] = previous
    return {"event_uuid": f"{slot_id}-{version}-{status}", "type": tipo, "version": 1,
            "occurred_at": "2026-10-19T10:00:00Z", "source": "C2", "aggregate_id": slot_id,
            "aggregate_version": version, "data": data}


def test_listar_artistas_publico_ordenado_con_num_songs(client):
    r = client.get("/api/v1/artists")
    assert r.status_code == 200
    nombres = [a["name"] for a in r.json()]
    assert nombres == sorted(nombres, key=str.lower)
    nova = next(a for a in r.json() if a["artist_id"] == "artist_nova")
    assert nova["num_songs"] == 3


def test_filtros_de_artistas(client):
    assert [a["artist_id"] for a in client.get("/api/v1/artists?genre=house").json()] == ["artist_lumen"]
    assert [a["artist_id"] for a in client.get("/api/v1/artists?q=vort").json()] == ["artist_vortex"]
    ids = {a["artist_id"] for a in client.get("/api/v1/artists?ids=artist_echo,artist_lumen,no_existe").json()}
    assert ids == {"artist_echo", "artist_lumen"}


def test_artista_inexistente_da_404_con_esquema_error(client):
    r = client.get("/api/v1/artists/no_existe")
    assert r.status_code == 404
    assert r.json() == {"success": False, "code": "NOT_FOUND", "error": "No existe el artista."}


def test_crear_artista_exige_admin(client):
    cuerpo = {"name": "Kora", "musicgenre": "techno"}
    assert client.post("/api/v1/artists", json=cuerpo).status_code == 401
    assert client.post("/api/v1/artists", json=cuerpo, headers=CLIENTE).status_code == 403
    r = client.post("/api/v1/artists", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    assert r.json()["status"] == "active" and r.json()["num_songs"] == 0


def test_crear_artista_validaciones(client):
    assert client.post("/api/v1/artists", json={"name": "X", "musicgenre": "polka"}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/artists", json={"musicgenre": "techno"}, headers=ADMIN).json()["code"] == "VALIDATION_ERROR"
    dup = {"artist_id": "artist_nova", "name": "Otra", "musicgenre": "techno"}
    assert client.post("/api/v1/artists", json=dup, headers=ADMIN).status_code == 409


def test_crear_artista_publica_ev06(client):
    from c3_catalogo.dao.factory import get_factory
    antes = len(get_factory().getOutboxDAO().get_events())
    client.post("/api/v1/artists", json={"artist_id": "artist_ev06", "name": "Ev", "musicgenre": "house"}, headers=ADMIN)
    eventos = get_factory().getOutboxDAO().get_events()
    assert len(eventos) == antes + 1
    assert eventos[-1]["type"] == "ArtistaActualizado"
    assert eventos[-1]["data"] == {"artist_id": "artist_ev06", "musicgenre": "house", "status": "active"}


def test_patch_vacio_da_400(client):
    assert client.patch("/api/v1/artists/artist_echo", json={}, headers=ADMIN).status_code == 400


def test_no_se_archiva_con_actuaciones_activas(client):
    client.post("/api/v1/artists", json={"artist_id": "artist_arch", "name": "Arch", "musicgenre": "trance"}, headers=ADMIN)
    r = client.post("/api/v1/domain-events", json=evento_slot("SlotProgramado", "slot_a1", "artist_arch", "scheduled", 1), headers=PUBLICADOR)
    assert r.status_code == 204
    r = client.patch("/api/v1/artists/artist_arch", json={"status": "archived"}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["details"] == {"slots": ["slot_a1"]}
    # Se cancela la actuacion; un mensaje antiguo (version 1) llega tarde y no la reactiva.
    client.post("/api/v1/domain-events", json=evento_slot("SlotModificado", "slot_a1", "artist_arch", "cancelled", 2), headers=PUBLICADOR)
    client.post("/api/v1/domain-events", json=evento_slot("SlotProgramado", "slot_a1", "artist_arch", "scheduled", 1), headers=PUBLICADOR)
    r = client.patch("/api/v1/artists/artist_arch", json={"status": "archived"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["status"] == "archived"
    # Archivado: ya no sale en el listado ni se valida para C2, pero su ficha sigue disponible.
    assert "artist_arch" not in [a["artist_id"] for a in client.get("/api/v1/artists").json()]
    assert client.get("/api/v1/artists/artist_arch/validation", headers=C2).json() == {"exists": False, "name": None}
    assert client.get("/api/v1/artists/artist_arch").status_code == 200


def test_cambio_de_artista_marca_moved_en_el_anterior(client):
    from c3_catalogo.dao.factory import get_factory
    client.post("/api/v1/domain-events", json=evento_slot("SlotProgramado", "slot_m1", "artist_lumen", "scheduled", 1), headers=PUBLICADOR)
    client.post("/api/v1/domain-events",
                json=evento_slot("SlotModificado", "slot_m1", "artist_echo", "confirmed", 2, previous="artist_lumen"), headers=PUBLICADOR)
    slots = get_factory().getArtistSlotDAO()
    assert slots.get_slots("artist_lumen")["slot_m1"] == {"status": "moved", "version": 2}
    assert slots.get_slots("artist_echo")["slot_m1"] == {"status": "confirmed", "version": 2}


def test_evento_desconocido_da_400(client):
    malo = evento_slot("SlotProgramado", "slot_x", "artist_nova", "scheduled", 1)
    malo["type"] = "EventoQueNoExiste"
    assert client.post("/api/v1/domain-events", json=malo, headers=PUBLICADOR).status_code == 400


def test_solo_el_publicador_puede_enviar_eventos(client):
    """Nadie mas puede meter eventos en la replica artist_slots, ni saltandose C8 (x-roles del YAML)."""
    evento = evento_slot("SlotProgramado", "slot_falso", "artist_nova", "scheduled", 1)
    assert client.post("/api/v1/domain-events", json=evento).status_code == 401
    for intruso in (CLIENTE, ADMIN, C2):
        assert client.post("/api/v1/domain-events", json=evento, headers=intruso).status_code == 403
    assert client.post("/api/v1/domain-events", json=evento, headers=PUBLICADOR).status_code == 204


def test_validacion_de_artista_activo(client):
    assert client.get("/api/v1/artists/artist_nova/validation", headers=C2).json() == {"exists": True, "name": "Nova Pulse"}
    assert client.get("/api/v1/artists/artist_nova/validation").status_code == 401


def test_canciones(client):
    r = client.get("/api/v1/songs?sort=-created_at&limit=2")
    assert [s["song_id"] for s in r.json()] == ["song4", "song5"]
    assert client.get("/api/v1/songs?sort=otro").status_code == 400
    assert len(client.get("/api/v1/artists/artist_nova/songs").json()) == 3
    assert client.get("/api/v1/artists/no_existe/songs").status_code == 404
    nueva = client.post("/api/v1/artists/artist_vortex/songs", json={"title": "Pulse", "duration": "4:20"}, headers=ADMIN)
    assert nueva.status_code == 201
    song = nueva.json()
    assert song["artist_id"] == "artist_vortex" and song["musicgenre"] == "dnb" and song["author"] == "Vortex"
    assert client.patch(f"/api/v1/songs/{song['song_id']}", json={"album": "Live"}, headers=ADMIN).json()["album"] == "Live"
    assert client.delete(f"/api/v1/songs/{song['song_id']}", headers=ADMIN).status_code == 204
    assert client.get(f"/api/v1/songs/{song['song_id']}").status_code == 404


def test_generos(client):
    assert {"genre_id": "techno", "description": "Techno"} in client.get("/api/v1/genres").json()
    assert client.post("/api/v1/genres", json={"genre_id": "techno", "description": "T"}, headers=ADMIN).status_code == 409
    assert client.post("/api/v1/genres", json={"genre_id": "hardstyle", "description": "Hardstyle"}, headers=ADMIN).status_code == 201
