"""Semana 3: llamadas HTTP de C2 (I-05 a C4, I-06 a C3) y publicador del outbox, sin red
(httpx.MockTransport hace de C3, C4, C5 y C7)."""
import copy
import json

import httpx
import pytest

from c2_escaleta.dao.factory import get_factory
from c2_escaleta.dao.memory import memory_store as store
from c2_escaleta.impl import llamadas
from c2_escaleta.impl.clientes import ClientesHttp, set_clientes
from c2_escaleta.impl.comun import crear_token, leer_token
from c2_escaleta.impl.publicador import Publicador

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
CUERPO_SLOT = {"stage_id": "stage_brasil_main", "artist_id": "artist_nova", "start": "2027-04-30T10:00:00+02:00",
               "end": "2027-04-30T11:00:00+02:00"}


class Red:
    """Hace de los demas microservicios: guarda las peticiones y responde lo que se le diga."""

    def __init__(self):
        self.peticiones = []
        self.caidos = set()            # puertos que no responden
        self.respuestas = {}           # (puerto, ruta) -> (status, json)

    def __call__(self, peticion):
        self.peticiones.append(peticion)
        if peticion.url.port in self.caidos:
            raise httpx.ConnectError("no responde", request=peticion)
        status, cuerpo = self.respuestas.get((peticion.url.port, peticion.url.path), (204, None))
        return httpx.Response(status, json=cuerpo) if cuerpo is not None else httpx.Response(status)


@pytest.fixture
def red():
    copia = (copy.deepcopy(store.EVENTS), copy.deepcopy(store.SLOTS), copy.deepcopy(store.OUTBOX))
    falsa = Red()
    llamadas.set_cliente(httpx.Client(transport=httpx.MockTransport(falsa)))
    set_clientes(ClientesHttp())
    yield falsa
    llamadas.set_cliente(None)
    set_clientes(None)
    store.EVENTS, store.SLOTS, store.OUTBOX = copia


def test_programar_pregunta_a_c4_y_c3_por_http_con_el_contexto_del_admin(client, red):
    red.respuestas[(8004, "/api/v1/events/event_brasil/stages")] = (200, [{"space_id": "stage_brasil_main"}])
    red.respuestas[(8003, "/api/v1/artists/artist_nova/validation")] = (200, {"exists": True, "name": "Nova (C3)"})
    r = client.post("/api/v1/events/event_brasil/slots", json=CUERPO_SLOT, headers=ADMIN)
    assert r.status_code == 201, r.text
    assert r.json()["artist_name"] == "Nova (C3)"
    assert [p.url.port for p in red.peticiones] == [8004, 8003]
    pase = leer_token(red.peticiones[0].headers["authorization"][7:])
    assert (pase.user_id, pase.role) == ("u_admin", "admin")                     # ADR-11: se propaga


def test_artista_archivado_en_c3_da_409(client, red):
    red.respuestas[(8004, "/api/v1/events/event_brasil/stages")] = (200, [{"space_id": "stage_brasil_main"}])
    red.respuestas[(8003, "/api/v1/artists/artist_nova/validation")] = (200, {"exists": False, "name": None})
    assert client.post("/api/v1/events/event_brasil/slots", json=CUERPO_SLOT, headers=ADMIN).status_code == 409


@pytest.mark.parametrize("puerto, quien", [(8004, "C4 Espacios"), (8003, "C3 Catálogo")])
def test_si_c4_o_c3_no_responden_503_y_no_se_guarda(client, red, puerto, quien):
    red.respuestas[(8004, "/api/v1/events/event_brasil/stages")] = (200, [{"space_id": "stage_brasil_main"}])
    red.respuestas[(8003, "/api/v1/artists/artist_nova/validation")] = (200, {"exists": True, "name": "Nova"})
    red.caidos.add(puerto)
    antes = len(store.SLOTS)
    r = client.post("/api/v1/events/event_brasil/slots", json=CUERPO_SLOT, headers=ADMIN)
    assert r.status_code == 503 and r.json()["error"] == f"{quien} no responde."
    assert len(store.SLOTS) == antes


def test_direcciones_con_variables_de_entorno(monkeypatch):
    assert llamadas.url("c3", "/x") == "http://127.0.0.1:8003/api/v1/x"
    monkeypatch.setenv("SUBSONIC_URL_C3", "http://c3:9000/")
    assert llamadas.url("c3", "/x") == "http://c3:9000/api/v1/x"


# ------------------------------------------------------------------ publicador

def publicar_evento(client):
    r = client.post("/api/v1/events", json={"name": "Subsonic Lisboa", "date": "2027-09-10", "location": "Lisboa"},
                    headers=ADMIN)
    assert r.status_code == 201
    return r.json()["event_id"]


def test_publicador_entrega_ev17_a_c4_y_c5_y_lo_marca(client, red):
    publicar_evento(client)
    outbox = get_factory().getOutboxDAO
    pendientes = len(outbox().get_pending())
    assert Publicador(outbox).pasada() == pendientes
    assert outbox().get_pending() == []
    ultimo = outbox().get_events()[-1]
    assert ultimo["type"] == "EventoCreado" and ultimo["published_at"]
    enviados = [(p.url.port, json.loads(p.content)["event_uuid"]) for p in red.peticiones]
    assert (8004, ultimo["event_uuid"]) in enviados and (8005, ultimo["event_uuid"]) in enviados
    peticion = red.peticiones[-1]
    assert peticion.url.path == "/api/v1/domain-events" and "published_at" not in json.loads(peticion.content)
    assert leer_token(peticion.headers["authorization"][7:]).role == "publicador"


def test_publicador_reintenta_solo_al_que_fallo(client, red):
    store.OUTBOX.clear()
    publicar_evento(client)
    outbox = get_factory().getOutboxDAO
    publicador = Publicador(outbox)
    red.caidos.add(8005)                                                         # C5 parado
    assert publicador.pasada() == 0 and len(outbox().get_pending()) == 1
    red.caidos.clear()
    red.peticiones.clear()
    assert publicador.pasada() == 1 and outbox().get_pending() == []
    assert [p.url.port for p in red.peticiones] == [8005]                        # C4 ya lo tenia


def test_publicador_no_reintenta_un_400(client, red):
    store.OUTBOX.clear()
    publicar_evento(client)
    red.respuestas[(8004, "/api/v1/domain-events")] = (400, {"error": "no vale"})
    outbox = get_factory().getOutboxDAO
    assert Publicador(outbox).pasada() == 1 and outbox().get_pending() == []


def test_reenviar_devuelve_la_respuesta_del_otro_y_503_si_no_responde(red):
    from c2_escaleta.impl.comun import Contexto
    red.respuestas[(8005, "/api/v1/tickets")] = (409, {"success": False, "error": "Agotado"})
    assert llamadas.reenviar("c5", "POST", "/tickets", cuerpo={"pass_id": "p"},
                             ctx=Contexto("u1", "client")) == (409, {"success": False, "error": "Agotado"})
    pase = leer_token(red.peticiones[-1].headers["authorization"][7:])
    assert (pase.user_id, pase.role) == ("u1", "client")
    llamadas.reenviar("c3", "GET", "/artists")                                   # visitante
    assert "authorization" not in red.peticiones[-1].headers
    red.caidos.add(8006)
    with pytest.raises(Exception) as error:
        llamadas.reenviar("c6", "GET", "/merch")
    assert error.value.status == 503
