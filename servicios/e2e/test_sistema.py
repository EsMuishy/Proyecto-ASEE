"""Los 8 microservicios funcionando juntos: llamadas sincronas (I-05, I-06, I-12) y eventos de dominio."""
import itertools
import uuid
from datetime import datetime, timezone

from conftest import como, esperar

ADMIN = como("u_admin", "admin")
CLIENTE = como("cliente_e2e", "client")
PROVEEDOR = como("proveedor_e2e", "provider")
PUBLICADOR = como("publicador", "publicador")       # el pase con el que entrega el publicador
_n = itertools.count(1)


def nuevo_evento(s):
    """C2 crea el borrador y publica EV-17; cuando C4 lo recibe se le puede crear un escenario (ADR-16)."""
    r = s.post("c2", "/events", {"name": f"Subsonic E2E {next(_n)}", "date": "2027-09-10", "end_date": "2027-09-11",
                                 "location": "Lisboa"}, ADMIN)
    assert r.status_code == 201, r.text
    event_id = r.json()["event_id"]
    cuerpo = {"event_id": event_id, "space_type": "escenario", "location": "Zona Norte", "size": 200, "price": 0.0}
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(s.post("c4", "/spaces", cuerpo, ADMIN)))
    assert r, "C4 no ha recibido EV-17 EventoCreado"
    return event_id, r.json()["space_id"]


def publicar(s, event_id):
    """C2 publica el evento: EV-03 EventoPublicado llega a C4, C5 y C7."""
    r = s.patch("c2", f"/events/{event_id}", {"status": "published"}, ADMIN)
    assert r.status_code == 200, r.text


def nuevo_abono(s, event_id, precio=40.0):
    cuerpo = {"event_id": event_id, "name": "Abono E2E", "price": precio, "quota": 10}
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(s.post("c5", "/passes", cuerpo, ADMIN)))
    assert r, "C5 no ha recibido EV-17 EventoCreado"
    return r.json()["pass_id"]


def ventas(s, event_id):
    """Lo que C7 sabe de las entradas de un evento (None si aun no le ha llegado nada)."""
    r = s.get("c7", f"/stats/events/{event_id}", ADMIN)
    return r.json() if r.status_code == 200 else None


def nuevo_artista(s, genero="techno"):
    artist_id = f"artist_e2e{next(_n)}"
    r = s.post("c3", "/artists", {"artist_id": artist_id, "name": f"E2E {artist_id}", "musicgenre": genero}, ADMIN)
    assert r.status_code == 201, r.text
    return artist_id


def slot(stage_id, artist_id, hora=22):
    return {"stage_id": stage_id, "artist_id": artist_id, "start": f"2027-09-10T{hora}:00:00+01:00",
            "end": f"2027-09-10T{hora}:45:00+01:00"}


def test_evento_creado_llega_a_c4_y_c5(sistema):
    event_id, stage_id = nuevo_evento(sistema)
    espacio = sistema.get("c4", f"/spaces/{stage_id}", ADMIN).json()
    assert espacio["event_name"].startswith("Subsonic E2E")                    # nombre copiado de EV-17
    abono = {"event_id": event_id, "name": "Abono E2E", "price": 50.0, "quota": 10}
    assert esperar(lambda: sistema.post("c5", "/passes", abono, ADMIN).status_code == 201), "C5 no ha recibido EV-17"


def test_programar_actuacion_pregunta_a_c4_y_c3_y_avisa_a_c3(sistema):
    event_id, stage_id = nuevo_evento(sistema)
    artist_id = nuevo_artista(sistema)       # solo existe en C3: las respuestas simuladas no lo conocen
    r = sistema.post("c2", f"/events/{event_id}/slots", slot(stage_id, artist_id), ADMIN)
    assert r.status_code == 201, r.text
    assert r.json()["artist_name"] == f"E2E {artist_id}"                         # I-06: nombre que da C3
    slot_id = r.json()["slot_id"]
    # I-05: el escenario de otro evento no vale; I-06: un artista que no existe tampoco
    r = sistema.post("c2", f"/events/{event_id}/slots", slot("stage_brasil_main", artist_id, 20), ADMIN)
    assert r.status_code == 409 and "escenario" in r.json()["error"]
    r = sistema.post("c2", f"/events/{event_id}/slots", slot(stage_id, "artist_no_existe", 20), ADMIN)
    assert r.status_code == 409 and "artista" in r.json()["error"]
    # EV-04 llega a la replica artist_slots de C3: ya no se puede archivar el artista (RN-C3-04)
    r = esperar(lambda: (lambda r: r if r.status_code == 409 else None)(
        sistema.patch("c3", f"/artists/{artist_id}", {"status": "archived"}, ADMIN)))
    assert r and r.json()["details"] == {"slots": [slot_id]}


def test_rol_cambiado_llega_a_c7(sistema):
    def proveedores():
        return sistema.get("c7", "/stats/summary", ADMIN).json()["users"]["by_role"].get("provider", 0)
    antes = proveedores()
    r = sistema.patch("c1", "/users/demo_client/role", {"role": "provider"}, ADMIN)
    assert r.status_code == 200, r.text
    assert esperar(lambda: proveedores() == antes + 1), "C7 no ha recibido EV-02 RolCambiado"


def test_recomendaciones_de_c7_usan_c3(sistema):
    nuevo = nuevo_artista(sistema, genero="techno")
    r = sistema.get("c7", "/recommendations/artists/artist_nova")
    assert r.status_code == 200, r.text
    assert (nuevo, "same_genre") in [(a["artist_id"], a["reason"]) for a in r.json()]
    assert sistema.get("c7", "/recommendations/artists/artist_no_existe").status_code == 404


def test_si_c7_esta_parado_recibe_el_pedido_al_volver(sistema):
    sistema.parar("c7")
    try:
        producto = sistema.post("c6", "/merch", {"name": "Gorra E2E", "category": "accesorio", "price": 20.0,
                                                 "stock": 10}, ADMIN).json()
        r = sistema.post("c6", "/orders", {"merch_id": producto["merch_id"], "quantity": 3}, CLIENTE)
        assert r.status_code == 201, r.text                       # C6 no depende de que C7 este arrancado
    finally:
        sistema.arrancar("c7")
        sistema.listo("c7")

    def unidades():
        stats = sistema.get("c7", "/stats/merch", ADMIN).json()
        return next((p["units"] for p in stats if p["merch_id"] == producto["merch_id"]), 0)
    assert esperar(lambda: unidades() == 3), "El publicador de C6 no ha reintentado EV-13 PedidoRealizado"


def test_sin_c3_no_se_programa_nada(sistema):
    event_id, stage_id = nuevo_evento(sistema)
    sistema.parar("c3")
    try:
        r = sistema.post("c2", f"/events/{event_id}/slots", slot(stage_id, "artist_nova"), ADMIN)
        assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"
        assert sistema.get("c2", f"/events/{event_id}/slots", ADMIN).json() == []      # no se ha guardado nada
        assert sistema.get("c7", "/recommendations/artists/artist_nova").status_code == 503
    finally:
        sistema.arrancar("c3")
        sistema.listo("c3")


def test_compra_y_cancelacion_de_una_entrada_llegan_a_c7(sistema):
    event_id, _ = nuevo_evento(sistema)
    pass_id = nuevo_abono(sistema, event_id, precio=40.0)
    publicar(sistema, event_id)
    # EV-03 tiene que llegar a C5 antes de poder vender (RN-C5-06)
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(
        sistema.post("c5", "/tickets", {"pass_id": pass_id}, CLIENTE)))
    assert r, "C5 no ha recibido EV-03 EventoPublicado"
    ticket_id = r.json()["ticket_id"]
    assert esperar(lambda: (ventas(sistema, event_id) or {}).get("tickets_sold") == 1), \
        "C7 no ha recibido EV-10 EntradaVendida"
    assert ventas(sistema, event_id)["revenue"] == 40.0

    r = sistema.post("c5", f"/tickets/{ticket_id}/cancellation", {"reason": "No puedo ir"}, CLIENTE)
    assert r.status_code == 200, r.text                                  # EV-11: C7 no cambia nada todavia
    assert ventas(sistema, event_id)["tickets_sold"] == 1
    r = sistema.post("c5", f"/tickets/{ticket_id}/cancellation/resolution", {"approve": True}, ADMIN)
    assert r.status_code == 200, r.text
    assert esperar(lambda: ventas(sistema, event_id)["tickets_cancelled"] == 1), \
        "C7 no ha recibido EV-12 EntradaCancelada"
    final = ventas(sistema, event_id)
    assert (final["tickets_sold"], final["revenue"]) == (0, 0.0)


def test_solicitud_y_aceptacion_de_un_alquiler_llegan_a_c7(sistema):
    event_id, _ = nuevo_evento(sistema)
    cuerpo = {"event_id": event_id, "space_type": "food truck", "location": "Zona Sur", "size": 18, "price": 650.0}
    r = sistema.post("c4", "/spaces", cuerpo, ADMIN)
    assert r.status_code == 201, r.text
    space_id = r.json()["space_id"]

    def espacios():
        return sistema.get("c7", "/stats/summary", ADMIN, event_id=event_id).json()["spaces"]
    assert esperar(lambda: espacios()["total"] == 1), "C7 no ha recibido EV-18 EspacioActualizado"

    publicar(sistema, event_id)
    # solo se alquilan espacios de eventos publicados (RN-C4-06): hay que esperar a que llegue EV-03
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(
        sistema.post("c4", f"/spaces/{space_id}/rentals", {"comment": "Food truck E2E"}, PROVEEDOR)))
    assert r, "C4 no ha recibido EV-03 EventoPublicado"
    rental_id = r.json()["rental_id"]
    assert esperar(lambda: espacios()["by_status"]["requested"] == 1), "C7 no ha recibido EV-07 AlquilerSolicitado"

    r = sistema.post("c4", f"/rentals/{rental_id}/resolution", {"approve": True}, ADMIN)
    assert r.status_code == 200, r.text
    assert esperar(lambda: espacios()["by_status"]["rented"] == 1), "C7 no ha recibido EV-08 EspacioAlquilado"
    assert espacios()["rental_revenue"] == 650.0


def test_cambiar_el_artista_de_una_actuacion_libera_al_anterior_en_c3(sistema):
    event_id, stage_id = nuevo_evento(sistema)
    antes, despues = nuevo_artista(sistema), nuevo_artista(sistema)
    r = sistema.post("c2", f"/events/{event_id}/slots", slot(stage_id, antes), ADMIN)
    assert r.status_code == 201, r.text
    slot_id = r.json()["slot_id"]

    def archivar(artist_id):
        return sistema.patch("c3", f"/artists/{artist_id}", {"status": "archived"}, ADMIN).status_code
    assert esperar(lambda: archivar(antes) == 409), "C3 no ha recibido EV-04 SlotProgramado"

    r = sistema.patch("c2", f"/slots/{slot_id}", {"artist_id": despues}, ADMIN)
    assert r.status_code == 200, r.text
    assert r.json()["artist_name"] == f"E2E {despues}"                     # I-06 tambien al modificar
    # EV-05 con previous_artist_id: el slot queda 'moved' en el anterior y pasa al nuevo (RN-C3-04)
    assert esperar(lambda: archivar(despues) == 409), "C3 no ha recibido EV-05 SlotModificado"
    assert archivar(antes) == 200


def test_renombrar_un_evento_cambia_el_nombre_en_sus_espacios_de_c4(sistema):
    event_id, stage_id = nuevo_evento(sistema)
    nombre = f"Subsonic Renombrado {next(_n)}"
    r = sistema.patch("c2", f"/events/{event_id}", {"name": nombre}, ADMIN)
    assert r.status_code == 200, r.text
    assert esperar(lambda: sistema.get("c4", f"/spaces/{stage_id}", ADMIN).json()["event_name"] == nombre), \
        "C4 no ha recibido EV-15 EventoModificado"


def test_el_consentimiento_de_c1_llega_a_c7(sistema):
    """EV-16: con consentimiento C7 guarda la afinidad por genero de las compras; al retirarlo la borra
    (RN-C7-05). Se ve en GET /recommendations/me: 'affinity' con afinidad, 'shared_event' sin ella."""
    cliente = como("demo_client", "client")
    event_id, stage_id = nuevo_evento(sistema)
    artista = nuevo_artista(sistema, genero="trance")
    r = sistema.post("c2", f"/events/{event_id}/slots", slot(stage_id, artista), ADMIN)
    assert r.status_code == 201, r.text
    pass_id = nuevo_abono(sistema, event_id)
    publicar(sistema, event_id)

    def motivos():
        r = sistema.get("c7", "/recommendations/me", cliente)
        assert r.status_code == 200, r.text
        return {a["reason"] for a in r.json()["artists"]}

    r = sistema.patch("c1", "/users/me", {"recommendations_opt_in": True}, cliente)
    assert r.status_code == 200 and r.json()["recommendations_opt_in"] is True, r.text
    # EV-16 (C1) y EV-10 (C5) vienen de publicadores distintos y pueden llegar en cualquier orden: si la
    # compra llega antes que el consentimiento no cuenta para la afinidad, asi que se compra otra.
    for _ in range(5):
        r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(
            sistema.post("c5", "/tickets", {"pass_id": pass_id}, cliente)))
        assert r, "C5 no ha recibido EV-03 EventoPublicado"
        if esperar(lambda: motivos() == {"affinity"}, 2):
            break
    assert motivos() == {"affinity"}, "C7 no ha recibido EV-16 con el consentimiento"

    r = sistema.patch("c1", "/users/me", {"recommendations_opt_in": False}, cliente)
    assert r.status_code == 200, r.text
    assert esperar(lambda: "affinity" not in motivos()), "C7 no ha recibido EV-16 con el consentimiento retirado"


def test_el_mismo_evento_entregado_dos_veces_cuenta_una_sola_vez_en_c7(sistema):
    """Entrega al menos una vez (ADR-13): si el publicador repite un evento, C7 lo descarta por su event_uuid."""
    event_id = f"event_dup{next(_n)}"
    evento = {"event_uuid": str(uuid.uuid4()), "type": "EntradaVendida", "version": 1,
              "occurred_at": datetime.now(timezone.utc).isoformat(), "source": "C5",
              "aggregate_id": "ticket_dup", "aggregate_version": 1,
              "data": {"ticket_id": "ticket_dup", "user_id": "cliente_e2e", "event_id": event_id,
                       "pass_id": "pass_dup", "price": 25.0}}
    for _ in range(2):
        r = sistema.post("c7", "/domain-events", evento, PUBLICADOR)
        assert r.status_code == 204, r.text
    datos = ventas(sistema, event_id)
    assert (datos["tickets_sold"], datos["revenue"]) == (1, 25.0)
