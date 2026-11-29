"""Los mismos flujos entrando por C8 (puerto 18000), como lo hacen la web y la app: sesion con cookie, rutas
que reparte a C1-C7, composiciones, encaminamiento /api/v1/cN/... y cierre de sesion por cambio de rol (EV-02)."""
import httpx

from conftest import PUERTOS, esperar
from test_sistema import _n, ventas


def entrar(rol):
    """Un cliente HTTP propio (con su cookie) que inicia sesion en C8 con el acceso de prueba."""
    web = httpx.Client(base_url=f"http://127.0.0.1:{PUERTOS['c8']}/api/v1", timeout=10)
    r = web.post("/auth/demo-session", json={"role": rol})
    assert r.status_code == 200 and r.json() == {"success": True, "role": rol}, r.text
    assert web.cookies.get("session_id"), "C8 no ha devuelto la cookie session_id"
    return web


def creado(r):
    assert r.status_code == 201, r.text
    return r.json()


def evento_publicado(admin, precio=30.0):
    """El administrador monta un evento por el encaminamiento de C8: evento (C2), food truck (C4), abono (C5)
    y lo publica. Espera a que C4 y C5 lo conozcan (EV-17 y EV-03)."""
    evento = creado(admin.post("/c2/events", json={"name": f"Subsonic Gateway {next(_n)}", "date": "2027-10-01",
                                                   "end_date": "2027-10-02", "location": "Oporto"}))
    event_id = evento["event_id"]
    espacio = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(admin.post("/c4/spaces", json={
        "event_id": event_id, "space_type": "food truck", "location": "Zona Este", "size": 15, "price": 500.0})))
    assert espacio, "C4 no ha recibido EV-17 EventoCreado"
    abono = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(admin.post("/c5/passes", json={
        "event_id": event_id, "name": "Abono Gateway", "price": precio, "quota": 5})))
    assert abono, "C5 no ha recibido EV-17 EventoCreado"
    r = admin.patch(f"/c2/events/{event_id}", json={"status": "published"})
    assert r.status_code == 200, r.text
    return event_id, espacio.json()["space_id"], abono.json()["pass_id"]


def test_sesion_y_permisos_de_c8(sistema):
    visitante = httpx.Client(base_url=f"http://127.0.0.1:{PUERTOS['c8']}/api/v1", timeout=10)
    assert visitante.get("/me").status_code == 401                              # sin sesion
    assert visitante.get("/events").status_code == 200                          # publica
    cliente = entrar("client")
    assert cliente.get("/me").json()["user_id"] == "demo_client"                # el user_id sale de la sesion
    assert cliente.get("/admin/users").status_code == 403                       # rol no permitido (x-roles)
    assert cliente.get("/c1/users").status_code == 403                          # tambien en el encaminamiento
    assert cliente.post("/c1/domain-events", json={}).status_code == 404        # interna: no se publica
    assert cliente.delete("/auth/session").status_code == 204
    assert cliente.get("/me").status_code == 401                                # la cookie ya no vale


def test_estado_dice_que_responden_todos(sistema):
    r = httpx.get(f"http://127.0.0.1:{PUERTOS['c8']}/api/v1/status", timeout=10)
    assert r.status_code == 200, r.text
    assert r.json()["mode"] == "memory"
    assert all(r.json()["services"].values()), r.json()["services"]


def test_compra_y_cancelacion_por_c8(sistema):
    admin, cliente = entrar("admin"), entrar("client")
    event_id, _, pass_id = evento_publicado(admin, precio=30.0)

    # C5 solo enseña los abonos de un evento publicado: hay que esperar a que le llegue EV-03
    detalle = esperar(lambda: (lambda r: r.json() if r.status_code == 200 and r.json()["passes"] else None)(
        cliente.get(f"/events/{event_id}")))
    assert detalle, "C8 no compone el evento con sus abonos"
    assert [p["pass_id"] for p in detalle["passes"]] == [pass_id]                  # composicion C2 + C3 + C5

    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(cliente.post("/tickets", json={"pass_id": pass_id})))
    assert r, "C5 no ha recibido EV-03 EventoPublicado"
    ticket_id = r.json()["ticket_id"]
    assert ticket_id in [t["ticket_id"] for t in cliente.get("/me/tickets").json()]

    assert cliente.post(f"/tickets/{ticket_id}/cancellation").status_code == 200
    assert ticket_id in [t["ticket_id"] for t in admin.get("/admin/cancellations").json()]
    r = admin.post(f"/admin/cancellations/{ticket_id}/resolution", json={"approve": True})
    assert r.status_code == 200 and r.json()["status"] == "cancelled", r.text
    assert esperar(lambda: (ventas(sistema, event_id) or {}).get("tickets_cancelled") == 1), \
        "C7 no ha recibido EV-12 EntradaCancelada"


def test_alquiler_por_c8(sistema):
    admin, proveedor = entrar("admin"), entrar("provider")
    event_id, space_id, _ = evento_publicado(admin)
    r = esperar(lambda: (lambda r: r if r.status_code == 201 else None)(
        proveedor.post(f"/spaces/{space_id}/rentals", json={"comment": "Por C8"})))
    assert r, "C4 no ha recibido EV-03 EventoPublicado"
    rental_id = r.json()["rental_id"]
    assert rental_id in [x["rental_id"] for x in admin.get("/admin/rentals").json()]
    r = admin.post(f"/admin/rentals/{rental_id}/resolution", json={"approve": True})
    assert r.status_code == 200, r.text
    assert any(x["rental_id"] == rental_id and x["status"] == "approved" for x in proveedor.get("/me/rentals").json())

    def alquilados():
        stats = admin.get("/stats").json()                                       # I-13: C7 por C8
        return stats["spaces"]["by_status"]["rented"]
    assert esperar(lambda: alquilados() >= 1), "C7 no ha recibido EV-08 EspacioAlquilado"


def test_tras_un_cambio_de_rol_la_sesion_antigua_da_401(sistema):
    """EV-02 RolCambiado llega a C8, que borra las sesiones del usuario (RN-C8-04)."""
    admin, proveedor = entrar("admin"), entrar("provider")
    assert proveedor.get("/me").status_code == 200
    r = admin.patch("/c1/users/demo_provider/role", json={"role": "client"})
    assert r.status_code == 200, r.text
    assert esperar(lambda: proveedor.get("/me").status_code == 401), "C8 no ha recibido EV-02 RolCambiado"
    admin.patch("/c1/users/demo_provider/role", json={"role": "provider"})     # se deja como estaba
