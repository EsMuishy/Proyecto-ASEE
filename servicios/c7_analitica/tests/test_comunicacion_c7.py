"""Semana 3: llamadas HTTP de C7 a C3 y C2 para las recomendaciones (I-12), sin red."""
import httpx
import pytest

from c7_analitica.impl import llamadas
from c7_analitica.impl.clientes import ClientesHttp, set_clientes


def artista(artist_id, genero, status="active"):
    return {"artist_id": artist_id, "name": artist_id.upper(), "musicgenre": genero, "image": None,
            "num_songs": 0, "status": status}


@pytest.fixture
def peticiones():
    vistas = []

    def responder(peticion):
        vistas.append(peticion)
        ruta, params = peticion.url.path, peticion.url.params
        if ruta == "/api/v1/artists/artist_a":
            return httpx.Response(200, json=artista("artist_a", "techno"))
        if ruta == "/api/v1/artists/artist_viejo":
            return httpx.Response(200, json=artista("artist_viejo", "techno", "archived"))
        if ruta == "/api/v1/artists":
            if "ids" in params:
                return httpx.Response(200, json=[artista(i, "house") for i in params["ids"].split(",")])
            return httpx.Response(200, json=[artista("artist_a", "techno"), artista("artist_b", "techno")])
        if ruta == "/api/v1/artists/artist_a/slots":
            return httpx.Response(200, json=[
                {"slot_id": "s1", "event_id": "event_brasil", "artist_id": "artist_a", "status": "confirmed"},
                {"slot_id": "s2", "event_id": "event_belgium", "artist_id": "artist_a", "status": "cancelled"}])
        return httpx.Response(404, json={"success": False})
    llamadas.set_cliente(httpx.Client(transport=httpx.MockTransport(responder)))
    yield vistas
    llamadas.set_cliente(None)
    set_clientes(None)


def test_clientes_http_de_c7(peticiones):
    c = ClientesHttp()
    assert c.artista("artist_a")["musicgenre"] == "techno"
    assert c.artista("artist_viejo") is None and c.artista("artist_no_existe") is None
    assert [a["artist_id"] for a in c.artistas(genre="techno")] == ["artist_a", "artist_b"]
    assert peticiones[-1].url.params["genre"] == "techno"
    assert [s["slot_id"] for s in c.actuaciones("artist_a")] == ["s1"]
    assert c.artistas(ids=[]) == []


def test_ids_de_100_en_100(peticiones):
    ids = [f"artist_{i}" for i in range(150)]
    assert len(ClientesHttp().artistas(ids=ids)) == 150
    assert [len(p.url.params["ids"].split(",")) for p in peticiones] == [100, 50]


def test_sin_c3_las_recomendaciones_dan_503(client):
    llamadas.set_cliente(httpx.Client(transport=httpx.MockTransport(
        lambda p: (_ for _ in ()).throw(httpx.ConnectError("no", request=p)))))
    set_clientes(ClientesHttp())
    try:
        r = client.get("/api/v1/recommendations/artists/artist_nova")
        assert r.status_code == 503 and r.json()["error"] == "C3 Catálogo no responde."
    finally:
        llamadas.set_cliente(None)
        set_clientes(None)
