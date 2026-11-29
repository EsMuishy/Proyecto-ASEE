"""
API JSON v1 del componente C8 (Front-end y API Gateway).

Implementa exactamente la especificacion openapi/c8-gateway.yaml (diseño *API first*):
  - mismas rutas, metodos y codigos de respuesta,
  - mismos esquemas (los DTO internos usan 'id'; aqui se adaptan a event_id, artist_id...),
  - mismo formato de error: {"success": false, "code": "...", "error": "..."}.

Cada endpoint delega en el Model, que hace el papel de los componentes C1–C7 mientras
el sistema sea un monolito. El comentario "-> Cx" indica el componente al que delega.
"""
import json
import os
from datetime import datetime
from typing import Literal, Optional

import yaml
from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from pydantic import BaseModel, Field

import settings
from controller.session import (create_session, get_session, destroy_session, has_role,
                                demo_session)

API_VERSION = "1.0.0"
OPENAPI_DIR = os.path.join(settings.BASE_DIR, "openapi")
SPECS = [
    ("c1-usuarios", "C1 · Usuarios e identidad"),
    ("c2-escaleta", "C2 · Escaleta"),
    ("c3-catalogo", "C3 · Catálogo artístico"),
    ("c4-espacios", "C4 · Espacios"),
    ("c5-entradas", "C5 · Venta de entradas"),
    ("c6-merchandising", "C6 · Merchandising"),
    ("c7-analitica", "C7 · Analítica"),
    ("c8-gateway", "C8 · Front-end y API Gateway"),
]


# ----------------------------------------------------------------------------------
#  Cuerpos de las peticiones (validados por FastAPI/pydantic)
# ----------------------------------------------------------------------------------
Role = Literal["client", "provider", "admin"]


class LoginRequest(BaseModel):
    id_token: str = Field(min_length=1)


class DemoLoginRequest(BaseModel):
    role: Role


class TicketPurchase(BaseModel):
    pass_id: str = Field(min_length=1)


class OrderCreate(BaseModel):
    merch_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=20)


class Resolution(BaseModel):
    approve: bool


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    email: Optional[str] = Field(default=None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    address: Optional[str] = Field(default=None, max_length=200)
    service_type: Optional[str] = None
    service_description: Optional[str] = Field(default=None, max_length=500)


# ----------------------------------------------------------------------------------
#  Utilidades: errores y adaptadores DTO interno -> esquema de la especificacion
# ----------------------------------------------------------------------------------
def error(status, code, message, details=None):
    body = {"success": False, "code": code, "error": message}
    if details is not None:
        body["details"] = details
    return JSONResponse(body, status_code=status)


UNAUTH = lambda: error(401, "UNAUTHENTICATED", "Se requiere iniciar sesión.")
FORBID = lambda roles: error(403, "FORBIDDEN", "Esta operación requiere el rol: " + ", ".join(roles) + ".")


def _auth(request, *roles):
    """Devuelve (session, None) o (None, respuesta_de_error)."""
    s = get_session(request)
    if s is None:
        return None, UNAUTH()
    if roles and not has_role(s, *roles):
        return None, FORBID(roles)
    return s, None


def _rechazo(model, por_defecto):
    """Respuesta de error cuando el Model dice que no: el codigo y mensaje del
    microservicio si los hay (modo microservicios), si no 409 con el mensaje dado."""
    err = model.last_error()
    status = err[0] if err and 400 <= err[0] < 600 else 409
    mensaje = (err[1] if err and err[1] else None) or por_defecto
    return error(status, {404: "NOT_FOUND", 403: "FORBIDDEN", 503: "SERVICE_UNAVAILABLE"}.get(status, "CONFLICT"), mensaje)


def _none(v):
    return None if v in ("", None) else v


def _iso(value):
    """'2026-09-01 18:30:00' -> '2026-09-01T18:30:00+02:00' (RFC 3339, con zona horaria)."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value))
        if dt.tzinfo is None:
            dt = dt.astimezone()
        return dt.isoformat(timespec="seconds")
    except ValueError:
        return str(value)


def _with_id(d, key):
    d = dict(d)
    new = {key: d.pop("id", None)}
    new.update(d)
    return new


def a_event(e):
    e = _with_id(e, "event_id")
    e.setdefault("end_date", None)
    e.setdefault("status", "published")
    for k in ("location", "description", "image"):
        e[k] = _none(e.get(k))
    e["services"] = e.get("services") or []
    e["artists"] = e.get("artists") or []
    return e


def a_artist(a):
    a = _with_id(a, "artist_id")
    for k in ("musicgenre", "description", "image", "spotify_id"):
        a[k] = _none(a.get(k))
    return a


def a_song(s):
    s = _with_id(s, "song_id")
    for k in ("author", "album", "musicgenre", "duration", "release", "preview_url", "created_at"):
        s[k] = _none(s.get(k))
    return s


def a_pass(p):
    p = _with_id(p, "pass_id")
    p["description"] = _none(p.get("description"))
    p["services"] = p.get("services") or []
    p.setdefault("quota", None)
    p.setdefault("available", None)
    return p


def a_space(s):
    s = _with_id(s, "space_id")
    for k in ("event_name", "location", "dimensions", "rented_by"):
        s[k] = _none(s.get(k))
    s.setdefault("capacity", None)
    s["included_services"] = s.get("included_services") or []
    return s


def a_merch(m):
    m = _with_id(m, "merch_id")
    for k in ("category", "description", "image"):
        m[k] = _none(m.get(k))
    return m


def a_ticket(t):
    t = _with_id(t, "ticket_id")
    t["purchase_date"] = _iso(t.get("purchase_date"))
    t.setdefault("qr_code", None)
    return t


def a_order(o):
    o = _with_id(o, "order_id")
    o["purchase_date"] = _iso(o.get("purchase_date"))
    o["total"] = round(float(o.get("price") or 0) * int(o.get("quantity") or 1), 2)
    return o


def a_user(u):
    return {
        "user_id": u.get("id"), "email": _none(u.get("email")), "name": _none(u.get("name")),
        "address": _none(u.get("address")), "role": u.get("role") or "client", "photo_url": None,
        "service_type": _none(u.get("service_type")),
        "service_description": _none(u.get("service_description")),
    }


def a_user_summary(u):
    return {"user_id": u.get("id"), "name": _none(u.get("name")), "email": _none(u.get("email")),
            "role": u.get("role") or "client", "service_type": _none(u.get("service_type"))}


def a_provider(p):
    return {"name": p.get("name") or "", "service_type": _none(p.get("service_type")),
            "service_description": _none(p.get("service_description"))}


J = json.loads


# ----------------------------------------------------------------------------------
#  Router
# ----------------------------------------------------------------------------------
def build_router(model, view):
    r = APIRouter(prefix="/api/v1")

    # ------------------------------------------------------------ Autenticacion
    @r.post("/auth/session")
    def login(req: LoginRequest, response: Response):          # -> C1
        try:
            user = J(model.checking_user_token(req.id_token))
        except Exception:
            user = {}
        if not user.get("id") or "session" not in user:
            return error(401, "UNAUTHENTICATED", "El ID token no es válido o ha caducado.")
        create_session(response, user["session"])
        return {"success": True, "role": user["session"].get("role", "client")}

    @r.post("/auth/demo-session")
    def demo_login(req: DemoLoginRequest, response: Response):  # -> C1 (usuario demo)
        if not settings.allow_demo_login():
            return error(403, "FORBIDDEN", "El acceso de prueba está desactivado (ALLOW_DEMO_LOGIN=0).")
        create_session(response, demo_session(model, req.role))
        return {"success": True, "role": req.role}

    @r.delete("/auth/session", status_code=204)
    def logout(request: Request):
        resp = Response(status_code=204)
        destroy_session(request, resp)
        return resp

    @r.get("/status")
    def status():
        return {"app": "Subsonic Festival", "version": API_VERSION, "mode": model.mode,
                "firebase_login": view.firebase_enabled,
                "time": datetime.now().astimezone().isoformat(timespec="seconds")}

    # ------------------------------------------------------------ Programacion
    @r.get("/events")
    def list_events(name: Optional[str] = None, date_from: Optional[str] = None,
                    date_to: Optional[str] = None):                                   # -> C2
        for v in (date_from, date_to):
            if v:
                try:
                    datetime.strptime(v, "%Y-%m-%d")
                except ValueError:
                    return error(400, "VALIDATION_ERROR", "Las fechas deben tener formato YYYY-MM-DD.")
        if name or date_from or date_to:
            data = J(model.search_events(name, date_from, date_to))
        else:
            data = J(model.get_events())
        return [a_event(e) for e in data]

    @r.get("/events/{event_id}")
    def event_detail(event_id: str):                                  # -> C2 + C3 + C5 (I-04)
        d = J(model.get_event_detail(event_id))
        if not d["event"].get("id"):
            return error(404, "NOT_FOUND", "No existe el evento.")
        return {"event": a_event(d["event"]), "artists": [a_artist(a) for a in d["artists"]],
                "passes": [a_pass(p) for p in d["passes"]]}

    # ------------------------------------------------------------ Catalogo
    @r.get("/artists")
    def list_artists():                                                             # -> C3
        return [a_artist(a) for a in J(model.get_artists_with_song_count())]

    @r.get("/artists/{artist_id}")
    def artist_detail(artist_id: str):                                  # -> C3 + C7
        a = J(model.get_artist(artist_id))
        if not a.get("id"):
            return error(404, "NOT_FOUND", "No existe el artista.")
        return {"artist": a_artist(a),
                "songs": [a_song(s) for s in J(model.get_songs_by_artist(artist_id))],
                "recommendations": [a_artist(x) for x in J(model.get_artist_recommendations(artist_id))]}

    # ------------------------------------------------------------ Espacios
    @r.get("/spaces")
    def list_spaces(space_type: Optional[str] = None, max_size: Optional[float] = None,
                    location: Optional[str] = None, max_price: Optional[float] = None):  # -> C4
        if any(v not in (None, "") for v in (space_type, max_size, location, max_price)):
            data = J(model.search_spaces(space_type or None, max_size, location or None, max_price))
        else:
            data = J(model.get_spaces())
        return [a_space(s) for s in data]

    @r.get("/spaces/{space_id}")
    def get_space(space_id: str):                                                   # -> C4
        s = J(model.get_space(space_id))
        if not s.get("id"):
            return error(404, "NOT_FOUND", "No existe el espacio.")
        return a_space(s)

    @r.post("/spaces/{space_id}/rentals", status_code=201)
    def request_rental(space_id: str, request: Request):                            # -> C4
        sess, err = _auth(request, "provider", "admin")
        if err:
            return err
        s = J(model.get_space(space_id))
        if not s.get("id"):
            return error(404, "NOT_FOUND", "No existe el espacio.")
        if s.get("status") != "free" or not model.request_space_rental(space_id, sess["id_user"]):
            return error(409, "CONFLICT", "El espacio no está libre.")
        return a_space(J(model.get_space(space_id)))

    # ------------------------------------------------------------ Tienda
    @r.get("/merch")
    def list_merch():                                                               # -> C6
        return [a_merch(m) for m in J(model.get_merch())]

    @r.post("/tickets", status_code=201)
    def buy_ticket(req: TicketPurchase, request: Request):                          # -> C5
        sess, err = _auth(request, "client", "admin")
        if err:
            return err
        ticket_id = model.buy_ticket(sess["id_user"], req.pass_id)
        if not ticket_id:
            return error(404, "NOT_FOUND", "El abono no existe.")
        return a_ticket(J(model.get_ticket(ticket_id)))

    @r.post("/tickets/{ticket_id}/cancellation")
    def request_cancellation(ticket_id: str, request: Request):                     # -> C5
        sess, err = _auth(request, "client", "admin")
        if err:
            return err
        t = J(model.get_ticket(ticket_id))
        if not t.get("id") or t.get("user_id") != sess["id_user"]:
            return error(404, "NOT_FOUND", "La entrada no existe o no es tuya.")
        if t.get("status") != "active":
            return error(409, "CONFLICT", "La entrada no está activa.")
        if not model.request_ticket_cancellation(ticket_id, sess["id_user"]):
            # Por ejemplo C5 la rechaza porque el evento ya ha empezado (RN-C5-03).
            return _rechazo(model, "No se puede cancelar esta entrada.")
        return a_ticket(J(model.get_ticket(ticket_id)))

    @r.post("/orders", status_code=201)
    def create_order(req: OrderCreate, request: Request):                           # -> C6
        sess, err = _auth(request, "client", "admin")
        if err:
            return err
        order_id = model.buy_merch(sess["id_user"], req.merch_id, req.quantity)
        if not order_id:
            return error(404, "NOT_FOUND", "El producto no existe.")
        for o in J(model.get_merch_orders_by_user(sess["id_user"])):
            if o.get("id") == order_id:
                return a_order(o)
        return error(500, "INTERNAL_ERROR", "El pedido se creó pero no se pudo recuperar.")

    @r.get("/providers")
    def list_providers():                                                           # -> C1
        return [a_provider(p) for p in J(model.get_providers())]

    # ------------------------------------------------------------ Mi cuenta
    @r.get("/me")
    def get_me(request: Request):                                                   # -> C1
        sess, err = _auth(request)
        if err:
            return err
        u = J(model.get_user(sess["id_user"]))
        if not u.get("id"):
            u = {"id": sess["id_user"], "email": sess.get("email_user"), "name": sess.get("name"),
                 "role": sess.get("role")}
        return a_user(u)

    @r.patch("/me")
    def update_me(req: UserUpdate, request: Request):                              # -> C1
        sess, err = _auth(request)
        if err:
            return err
        data = req.model_dump(exclude_none=True)
        if not data:
            return error(400, "VALIDATION_ERROR", "Indica al menos un campo a modificar.")
        if not model.update_user(sess["id_user"], data):
            return error(404, "NOT_FOUND", "No existe el perfil del usuario.")
        if data.get("name"):
            sess["name"] = data["name"]
        return a_user(J(model.get_user(sess["id_user"])))

    @r.get("/me/tickets")
    def my_tickets(request: Request):                                               # -> C5
        sess, err = _auth(request, "client", "admin")
        if err:
            return err
        return [a_ticket(t) for t in J(model.get_tickets_by_user(sess["id_user"]))]

    @r.get("/me/orders")
    def my_orders(request: Request):                                                # -> C6
        sess, err = _auth(request, "client", "admin")
        if err:
            return err
        return [a_order(o) for o in J(model.get_merch_orders_by_user(sess["id_user"]))]

    @r.get("/me/rentals")
    def my_rentals(request: Request):                                               # -> C4
        sess, err = _auth(request, "provider", "admin")
        if err:
            return err
        return [a_space(s) for s in J(model.get_spaces_by_provider(sess["id_user"]))]

    # ------------------------------------------------------------ Administracion
    @r.get("/admin/users")
    def admin_users(request: Request):                                              # -> C1
        _, err = _auth(request, "admin")
        return err or [a_user_summary(u) for u in J(model.get_all_users())]

    @r.get("/admin/cancellations")
    def admin_cancellations(request: Request):                                      # -> C5
        _, err = _auth(request, "admin")
        return err or [a_ticket(t) for t in J(model.get_cancellation_requests())]

    @r.post("/admin/cancellations/{ticket_id}/resolution")
    def admin_resolve_cancellation(ticket_id: str, req: Resolution, request: Request):  # -> C5
        _, err = _auth(request, "admin")
        if err:
            return err
        # Se busca entre las cancelaciones pendientes: contra C8, get_ticket solo
        # ve las entradas de quien tiene la sesion (el admin) y no las del cliente.
        pendientes = {x.get("id"): x for x in J(model.get_cancellation_requests())}
        t = pendientes.get(ticket_id)
        if not t:
            if J(model.get_ticket(ticket_id)).get("id"):
                return error(409, "CONFLICT", "La entrada no tiene una cancelación pendiente.")
            return error(404, "NOT_FOUND", "No existe la entrada o no tiene una cancelación pendiente.")
        if not model.resolve_cancellation(ticket_id, req.approve):
            return _rechazo(model, "No se pudo resolver la cancelación.")
        return a_ticket({**t, "status": "cancelled" if req.approve else "active"})

    @r.get("/admin/rentals")
    def admin_rentals(request: Request):                                            # -> C4
        _, err = _auth(request, "admin")
        return err or [a_space(s) for s in J(model.get_rental_requests())]

    @r.post("/admin/rentals/{space_id}/resolution")
    def admin_resolve_rental(space_id: str, req: Resolution, request: Request):     # -> C4
        _, err = _auth(request, "admin")
        if err:
            return err
        s = J(model.get_space(space_id))
        if not s.get("id"):
            return error(404, "NOT_FOUND", "No existe el espacio.")
        if s.get("status") != "requested":
            return error(409, "CONFLICT", "El espacio no tiene una solicitud pendiente.")
        model.resolve_rental(space_id, req.approve)
        return a_space(J(model.get_space(space_id)))

    @r.get("/stats")
    def stats(request: Request):                                                    # -> C7
        _, err = _auth(request, "admin")
        return err or J(model.get_statistics())

    return r


# ----------------------------------------------------------------------------------
#  Instalacion en la app: router, errores 400, /docs con la especificacion y visor de specs
# ----------------------------------------------------------------------------------
def install_api(app: FastAPI, model, view):
    app.include_router(build_router(model, view))

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        if request.url.path.startswith("/api/v1"):
            details = [{"field": ".".join(str(x) for x in e.get("loc", [])[1:]), "message": e.get("msg")}
                       for e in exc.errors()]
            return error(400, "VALIDATION_ERROR", "Petición no válida.", {"fields": details})
        return await request_validation_exception_handler(request, exc)

    # /docs muestra la especificacion DISEÑADA (openapi/c8-gateway.yaml), no la generada
    # a partir del codigo: asi se prueba que la implementacion cumple el contrato.
    def custom_openapi():
        if app.openapi_schema is None:
            with open(os.path.join(OPENAPI_DIR, "c8-gateway.yaml"), encoding="utf-8") as f:
                app.openapi_schema = yaml.safe_load(f)
        return app.openapi_schema

    app.openapi = custom_openapi

    @app.get("/openapi/{name}.yaml", include_in_schema=False)
    def spec_file(name: str):
        if name not in dict(SPECS):
            return error(404, "NOT_FOUND", "No existe esa especificación.")
        return FileResponse(os.path.join(OPENAPI_DIR, name + ".yaml"), media_type="application/yaml")

    @app.get("/api-docs", include_in_schema=False)
    def api_docs_index(request: Request):
        return view.get_api_docs_view(request, {"specs": SPECS, "session": get_session(request)})

    @app.get("/api-docs/{name}", include_in_schema=False)
    def api_docs_one(name: str):
        if name not in dict(SPECS):
            return error(404, "NOT_FOUND", "No existe esa especificación.")
        title = dict(SPECS)[name]
        return HTMLResponse(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{title} — OpenAPI</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css"></head>
<body><div style="padding:8px 16px;font-family:sans-serif"><a href="/api-docs">&larr; Todas las especificaciones</a></div>
<div id="ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({{url: "/openapi/{name}.yaml", dom_id: "#ui"}});</script>
<noscript>Necesitas conexión a Internet para cargar Swagger UI. El fichero está en /openapi/{name}.yaml</noscript>
</body></html>""")
