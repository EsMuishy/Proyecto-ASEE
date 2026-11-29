# ======================================================================
#  CONTROLLER — API web FastAPI de Subsonic Festival
#
#  Recibe las peticiones HTTP, comprueba la sesion y el rol, llama al
#  Model y le pasa el resultado a la View (HTML) o lo devuelve como JSON.
#
#  Secciones:
#    1. Arranque y sesiones
#    2. Autenticacion (login Firebase, login demo, logout)
#    3. Vistas publicas (visitante)
#    4. Cliente  (entradas y merch)
#    5. Perfil
#    6. Proveedor (espacios)
#    7. Administrador (panel + estadisticas)
#    8. API JSON (/api/v1/...) -> controller/api_v1.py
# ======================================================================
import json
import os
from datetime import datetime

from fastapi import FastAPI, Request, Response
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import settings
from model.model import Model
from view.view import View

STATIC_DIR = os.path.join(settings.BASE_DIR, "view", "static")

app = FastAPI(title="Subsonic Festival",
              description="ASEE 2026/27 — API web del festival Subsonic",
              swagger_ui_parameters={"persistAuthorization": True})
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

mymodelcomponent = Model()
myviewcomponent = View(app_mode=mymodelcomponent.mode,
                       firebase_web_config=settings.load_firebase_web_config(),
                       allow_demo_login=settings.allow_demo_login())

# ----------------------------------------------------------------------
# 1. SESIONES (ver controller/session.py)
# ----------------------------------------------------------------------
from controller.session import (sessions, SESSION_SECONDS, create_session as _create_session,
                                get_session as _get_session, has_role as _has_role,
                                demo_session, destroy_session as _destroy_session)
from controller.api_v1 import install_api

if mymodelcomponent.mode == "microservicios":
    from model.dao.microservicios.cliente import sesion_c8, estado_c8, hubo_fallo

    @app.middleware("http")
    async def cookie_de_c8(request: Request, call_next):
        """Pone la cookie de C8 de la sesion actual en un contextvar para los DAO, y un
        marcador de fallo nuevo para esta peticion."""
        sess = _get_session(request)
        token = sesion_c8.set(sess.get("c8_session_id") if sess else None)
        token_estado = estado_c8.set({"fallo": False})
        try:
            return await call_next(request)
        finally:
            sesion_c8.reset(token)
            estado_c8.reset(token_estado)

    # Si alguna llamada a C8 ha fallado, las plantillas lo avisan (base.html)
    myviewcomponent.data_error = hubo_fallo

# API JSON v1 (especificacion openapi/c8-gateway.yaml), /docs y visor /api-docs
install_api(app, mymodelcomponent, myviewcomponent)


def _forbidden_json(msg="No tienes permiso para esta accion"):
    return JSONResponse({"success": False, "error": msg}, status_code=403)


def _error_de(por_defecto):
    """Mensaje del ultimo error de los microservicios, o el de por defecto (memoria/Firebase)."""
    err = mymodelcomponent.last_error()
    return (err[1] if err and err[1] else None) or por_defecto


def _sin_datos(request, session):
    """
    Pagina para cuando no llega lo que se ha pedido: 503 si algun microservicio ha fallado en esta
    peticion (C8 devuelve 503, por ejemplo, si C3 no responde al componer un evento) y 404 si
    de verdad no existe. En memoria y Firebase data_error() es siempre False: siempre 404.
    """
    if myviewcomponent.data_error():
        return myviewcomponent.get_unavailable_view(request, {"session": session})
    return myviewcomponent.get_not_found_view(request, {"session": session})


def _evento_abierto(evento):
    """
    True si el evento sigue abierto: publicado (o sin estado, como en PI) y no ha pasado.
    Es lo que exigen C4 para alquilar (RN-C4-06) y C5 para cancelar (RN-C5-03).
    """
    if not evento or evento.get("status") in ("finished", "draft"):
        return False
    fin = evento.get("end_date") or evento.get("date") or ""
    return not fin or fin[:10] >= datetime.now().strftime("%Y-%m-%d")


# ======================================================================
# 2. AUTENTICACION
# ======================================================================
@app.post("/login")
async def login(data: dict, response: Response):
    """
    Recibe el ID token que genera Firebase Auth en el navegador (Google o
    email/contraseña), lo verifica con el Admin SDK y crea la sesion.
    Si el usuario no existe en Firestore se crea con rol 'client'.
    """
    token = data.get("token")
    if not token:
        return {"success": False, "error": "Falta el token"}
    try:
        user = json.loads(mymodelcomponent.checking_user_token(token))
        if not user.get("id"):
            return {"success": False, "error": "Token no valido"}
        _create_session(response, user["session"])
        return {"success": True, "role": user["session"].get("role")}
    except Exception as e:
        return {"success": False, "error": str(e)}


# Alias que usa el front-end (se mantienen por compatibilidad)
@app.post("/login-google")
async def login_google(data: dict, response: Response):
    return await login(data, response)


@app.post("/login-credentials")
async def login_credentials(data: dict, response: Response):
    return await login(data, response)


@app.get("/demo-login/{role}")
def demo_login(role: str):
    """
    Acceso rapido sin Firebase Auth: entra como demo_client, demo_provider
    o demo_admin. Pensado para desarrollo y para probar sin conexion.
    Se desactiva con ALLOW_DEMO_LOGIN=0.
    """
    if not settings.allow_demo_login():
        return RedirectResponse(url="/login", status_code=303)
    if role not in ("client", "provider", "admin"):
        role = "client"
    try:
        session = demo_session(mymodelcomponent, role)
    except RuntimeError as e:          # modo microservicios con C8 parado
        print(f"Login demo: {e}")
        return RedirectResponse(url="/login", status_code=303)
    resp = RedirectResponse(url="/dashboard", status_code=303)
    _create_session(resp, session)
    return resp


@app.post("/logout")
async def logout(request: Request, response: Response):
    _destroy_session(request, response)
    return {"success": True}


# ======================================================================
# 3. VISTAS PUBLICAS (visitante, sin login)
# ======================================================================
@app.get("/")
def index(request: Request):
    session = _get_session(request)
    events = json.loads(mymodelcomponent.get_events())
    artists = json.loads(mymodelcomponent.get_artists())
    # Precio "desde" de cada evento, para el evento destacado de la portada
    min_price = {g["event_id"]: min(p["price"] for p in g["passes"])
                 for g in json.loads(mymodelcomponent.get_shop_passes()) if g["passes"]}
    return myviewcomponent.get_index_view(request, {
        "events": events, "session": session, "artists": artists[:6], "min_price": min_price,
        "counts": {
            "artists": len(artists),
            "spaces": len(json.loads(mymodelcomponent.get_spaces())),
        }})


@app.get("/login")
def login_view(request: Request):
    if _get_session(request):
        return RedirectResponse(url="/dashboard", status_code=303)
    return myviewcomponent.get_login_view(request)


@app.get("/events/search")
def search_events(request: Request, name: str = None,
                  date_from: str = None, date_to: str = None):
    session = _get_session(request)
    events = json.loads(mymodelcomponent.search_events(name, date_from, date_to))
    return myviewcomponent.get_index_view(request, {
        "events": events, "session": session,
        "search": {"name": name, "date_from": date_from, "date_to": date_to}})


@app.get("/events/{event_id}")
def event_detail(request: Request, event_id: str):
    session = _get_session(request)
    detail = json.loads(mymodelcomponent.get_event_detail(event_id))
    if not detail["event"].get("id"):
        return _sin_datos(request, session)
    detail["session"] = session
    return myviewcomponent.get_event_detail_view(request, detail)


@app.get("/tienda")
def tienda(request: Request):
    session = _get_session(request)
    groups = json.loads(mymodelcomponent.get_shop_passes())
    return myviewcomponent.get_tienda_view(request, {"groups": groups, "session": session})


@app.get("/merch")
def merch(request: Request):
    session = _get_session(request)
    items = json.loads(mymodelcomponent.get_merch())
    return myviewcomponent.get_merch_view(request, {"merch": items, "session": session})


@app.get("/providers")
def providers(request: Request):
    session = _get_session(request)
    provs = json.loads(mymodelcomponent.get_providers())
    return myviewcomponent.get_providers_view(request, {"providers": provs, "session": session})


@app.get("/artists")
def artists(request: Request):
    session = _get_session(request)
    artists = json.loads(mymodelcomponent.get_artists_with_song_count())
    return myviewcomponent.get_artists_view(request, {"artists": artists, "session": session})


@app.get("/artists/{artist_id}")
def artist_detail(request: Request, artist_id: str):
    session = _get_session(request)
    artist = json.loads(mymodelcomponent.get_artist(artist_id))
    if not artist.get("id"):
        return _sin_datos(request, session)
    songs = json.loads(mymodelcomponent.get_songs_by_artist(artist_id))
    recs = json.loads(mymodelcomponent.get_artist_recommendations(artist_id))
    return myviewcomponent.get_artist_detail_view(request, {
        "artist": artist, "songs": songs, "recommendations": recs, "session": session})


@app.get("/spaces")
def spaces(request: Request, space_type: str = None, max_size: str = None,
           location: str = None, max_price: str = None):
    session = _get_session(request)
    # Los formularios HTML mandan "" cuando un campo esta vacio -> lo tratamos como None
    def _num(v):
        try:
            return float(v) if v not in (None, "") else None
        except ValueError:
            return None
    space_type = space_type or None
    location = location or None
    max_size, max_price = _num(max_size), _num(max_price)
    if any(v is not None for v in (space_type, max_size, location, max_price)):
        spaces = json.loads(mymodelcomponent.search_spaces(
            space_type, max_size, location, max_price))
    else:
        spaces = json.loads(mymodelcomponent.get_spaces())
    return myviewcomponent.get_spaces_view(request, {
        "spaces": spaces, "session": session,
        "filters": {"space_type": space_type, "max_size": max_size,
                    "location": location, "max_price": max_price}})


@app.get("/spaces/{space_id}")
def space_detail(request: Request, space_id: str):
    session = _get_session(request)
    space = json.loads(mymodelcomponent.get_space(space_id))
    if not space.get("id"):
        return _sin_datos(request, session)
    # Solo se puede pedir un espacio libre, que no sea escenario (RN-C4-03)
    # y cuyo evento siga abierto (RN-C4-06).
    if space.get("status") != "free":
        motivo = "Espacio no disponible"
    elif (space.get("space_type") or "").lower() == "escenario":
        motivo = "Los escenarios no se alquilan"
    elif not _evento_abierto(json.loads(mymodelcomponent.get_event(space.get("event_id")))):
        motivo = "El evento ha finalizado"
    else:
        motivo = None
    return myviewcomponent.get_space_detail_view(request, {
        "space": space, "session": session, "can_rent": motivo is None, "rent_reason": motivo})


@app.get("/dashboard")
def dashboard(request: Request):
    """Pagina de inicio tras el login; cambia segun el rol."""
    session = _get_session(request)
    if not session:
        return RedirectResponse(url="/login", status_code=303)
    if _has_role(session, "admin"):
        return RedirectResponse(url="/admin", status_code=303)
    data = {"session": session}
    if _has_role(session, "provider"):
        data["spaces"] = json.loads(mymodelcomponent.get_free_spaces())
        data["my_spaces"] = json.loads(
            mymodelcomponent.get_spaces_by_provider(session["id_user"]))
    else:
        data["events"] = json.loads(mymodelcomponent.get_events())
        data["tickets"] = json.loads(
            mymodelcomponent.get_tickets_by_user(session["id_user"]))
    return myviewcomponent.get_dashboard_view(request, data)


# ======================================================================
# 4. CLIENTE: entradas y merch
# ======================================================================
@app.post("/tickets/buy")
async def buy_ticket(request: Request, data: dict):
    session = _get_session(request)
    if not _has_role(session, "client"):
        return _forbidden_json("Solo los clientes pueden comprar entradas")
    ticket_id = mymodelcomponent.buy_ticket(session["id_user"], data.get("pass_id"))
    if ticket_id:
        return {"success": True, "ticket_id": ticket_id}
    return {"success": False, "error": _error_de("No se pudo crear la entrada")}


@app.get("/my-tickets")
def my_tickets(request: Request):
    session = _get_session(request)
    if not _has_role(session, "client", "admin"):
        return RedirectResponse(url="/login", status_code=303)
    tickets = json.loads(mymodelcomponent.get_tickets_by_user(session["id_user"]))
    orders = json.loads(mymodelcomponent.get_merch_orders_by_user(session["id_user"]))
    # Solo se puede cancelar una entrada activa de un evento que no ha pasado (RN-C5-03).
    eventos = {e["id"]: e for e in json.loads(mymodelcomponent.get_events())}
    for t in tickets:
        evento = eventos.get(t.get("event_id")) or {"date": t.get("event_date")}
        t["can_cancel"] = t.get("status") == "active" and _evento_abierto(evento)
    return myviewcomponent.get_my_tickets_view(
        request, {"tickets": tickets, "orders": orders, "session": session})


@app.post("/tickets/{ticket_id}/cancel")
async def cancel_ticket(request: Request, ticket_id: str):
    session = _get_session(request)
    if not session:
        return _forbidden_json("No has iniciado sesion")
    # El DAO comprueba ademas que la entrada pertenece al usuario
    ok = mymodelcomponent.request_ticket_cancellation(ticket_id, session["id_user"])
    return {"success": ok,
            "error": None if ok else _error_de("No se pudo solicitar la cancelación")}


@app.post("/merch/buy")
async def buy_merch(request: Request, data: dict):
    session = _get_session(request)
    if not _has_role(session, "client"):
        return _forbidden_json("Solo los clientes pueden comprar merchandising")
    try:
        quantity = max(1, int(data.get("quantity", 1)))
    except (TypeError, ValueError):
        quantity = 1
    order_id = mymodelcomponent.buy_merch(session["id_user"], data.get("merch_id"), quantity)
    if order_id:
        return {"success": True, "order_id": order_id}
    return {"success": False, "error": _error_de("No se pudo completar la compra")}


# ======================================================================
# 5. PERFIL (cualquier usuario con sesion)
# ======================================================================
@app.get("/profile")
def profile(request: Request):
    session = _get_session(request)
    if not session:
        return RedirectResponse(url="/login", status_code=303)
    user = json.loads(mymodelcomponent.get_user(session["id_user"]))
    return myviewcomponent.get_profile_view(request, {"user": user, "session": session})


@app.post("/profile/update")
async def update_profile(request: Request, data: dict):
    session = _get_session(request)
    if not session:
        return _forbidden_json("No has iniciado sesion")
    # Solo puede actualizar SU propio perfil (el id sale de la sesion, no del body)
    ok = mymodelcomponent.update_user(session["id_user"], data)
    if ok and data.get("name"):
        session["name"] = data["name"]
    return {"success": ok}


# ======================================================================
# 6. PROVEEDOR: alquiler de espacios
# ======================================================================
@app.post("/spaces/{space_id}/rent")
async def rent_space(request: Request, space_id: str):
    session = _get_session(request)
    if not _has_role(session, "provider"):
        return _forbidden_json("Solo los proveedores pueden alquilar espacios")
    ok = mymodelcomponent.request_space_rental(space_id, session["id_user"])
    return {"success": ok, "error": None if ok else _error_de("El espacio ya no esta libre")}


@app.get("/provider/history")
def provider_history(request: Request):
    session = _get_session(request)
    if not _has_role(session, "provider", "admin"):
        return RedirectResponse(url="/login", status_code=303)
    spaces = json.loads(mymodelcomponent.get_spaces_by_provider(session["id_user"]))
    return myviewcomponent.get_provider_history_view(
        request, {"spaces": spaces, "session": session})


# ======================================================================
# 7. ADMINISTRADOR
# ======================================================================
@app.get("/admin")
def admin_panel(request: Request):
    session = _get_session(request)
    if not _has_role(session, "admin"):
        return RedirectResponse(url="/login", status_code=303)
    return myviewcomponent.get_admin_view(request, {
        "session": session,
        "cancellations": json.loads(mymodelcomponent.get_cancellation_requests()),
        "rentals": json.loads(mymodelcomponent.get_rental_requests()),
        "users": json.loads(mymodelcomponent.get_all_users()),
    })


@app.post("/admin/cancellations/{ticket_id}/resolve")
async def admin_resolve_cancellation(request: Request, ticket_id: str, data: dict):
    if not _has_role(_get_session(request), "admin"):
        return _forbidden_json()
    ok = mymodelcomponent.resolve_cancellation(ticket_id, bool(data.get("approve", False)))
    return {"success": ok}


@app.post("/admin/rentals/{space_id}/resolve")
async def admin_resolve_rental(request: Request, space_id: str, data: dict):
    if not _has_role(_get_session(request), "admin"):
        return _forbidden_json()
    ok = mymodelcomponent.resolve_rental(space_id, bool(data.get("approve", False)))
    return {"success": ok}


@app.get("/admin/stats")
def admin_stats(request: Request):
    session = _get_session(request)
    if not _has_role(session, "admin"):
        return RedirectResponse(url="/login", status_code=303)
    stats = json.loads(mymodelcomponent.get_statistics())
    # C7 puede dar el id del producto en vez del nombre: se traduce con el catalogo de merch
    merch_names = {m["id"]: m["name"] for m in json.loads(mymodelcomponent.get_merch())}
    return myviewcomponent.get_stats_view(request, {"stats": stats, "session": session,
                                                    "merch_names": merch_names})


# ======================================================================
# 8. API JSON  ->  controller/api_v1.py  (prefijo /api/v1)
#    Especificacion: openapi/c8-gateway.yaml. Documentacion interactiva: /docs
# ======================================================================
