import os
from fastapi import Request
from fastapi.templating import Jinja2Templates

# Ruta absoluta a view/templates: funciona se arranque desde donde se arranque.
TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# --- Filtros de presentacion (formato espanol). Solo cambian como se ve un dato, no el dato. ---
_MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
ROLES = {"client": "Cliente", "provider": "Proveedor", "admin": "Admin", "visitor": "Visitante"}


def eur(valor):
    """120.0 -> '120 €'; 1234.5 -> '1.234,50 €' (con espacio que no se parte)."""
    try:
        x = float(valor)
    except (TypeError, ValueError):
        return f"{valor}\u00a0€"
    if x.is_integer():
        texto = f"{int(x):,}".replace(",", ".")
    else:
        texto = f"{x:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"{texto}\u00a0€"


def num(valor):
    """18.0 -> '18'; 12.5 -> '12,5' (para metros cuadrados y cantidades)."""
    try:
        x = float(valor)
    except (TypeError, ValueError):
        return valor
    return str(int(x)) if x.is_integer() else f"{x:,.1f}".replace(",", "#").replace(".", ",").replace("#", ".")


def fecha(valor):
    """'2027-04-30' -> '30 abr 2027'; '2026-09-10 14:05:00' -> '10 sep 2026 · 14:05'."""
    texto = str(valor or "")
    try:
        anio, mes, dia = int(texto[0:4]), int(texto[5:7]), int(texto[8:10])
    except ValueError:
        return texto
    salida = f"{dia} {_MESES[mes - 1]} {anio}"
    hora = texto[11:16]
    return f"{salida} · {hora}" if len(hora) == 5 and hora != "00:00" else salida


def plural(n, uno, varios):
    return f"{n} {uno if n == 1 else varios}"


def dias_hasta(valor):
    """Dias que faltan hasta una fecha 'AAAA-MM-DD' (negativo si ya paso; None si no se entiende)."""
    from datetime import date
    try:
        return (date.fromisoformat(str(valor)[:10]) - date.today()).days
    except ValueError:
        return None


def partes_fecha(valor):
    """'2027-04-30' -> ('30', 'abr', '2027') para el bloque de fecha grande."""
    texto = str(valor or "")
    try:
        return str(int(texto[8:10])), _MESES[int(texto[5:7]) - 1], texto[0:4]
    except (ValueError, IndexError):
        return texto, "", ""


# Estado -> (texto, clase de color) para las etiquetas de estado
ESTADOS = {
    "active": ("Activa", "ok"), "cancellation_requested": ("Cancelación solicitada", "pending"),
    "cancelled": ("Cancelada", "cancel"), "requested": ("Pendiente de aprobación", "pending"),
    "rented": ("Alquilado", "ok"), "free": ("Libre", "ok"),
}

templates.env.filters.update(eur=eur, fecha=fecha, num=num, dias_hasta=dias_hasta, partes_fecha=partes_fecha)
templates.env.globals.update(plural=plural, ROLES=ROLES, ESTADOS=ESTADOS)


class View:
    """
    Capa View: solo renderiza plantillas Jinja2. No tiene logica de negocio.

    Todas las plantillas reciben un unico diccionario 'data' (lo que manda
    el controller) y, ademas, unas variables globales disponibles en
    cualquier plantilla:
        app_mode            'firebase' o 'memory'
        firebase_config     config web de Firebase (o None si no hay)
        firebase_enabled    True si se puede usar el login con Google/email
        allow_demo_login    True si se muestran los botones de acceso demo
    """

    def __init__(self, app_mode="memory", firebase_web_config=None, allow_demo_login=True):
        self.firebase_enabled = firebase_web_config is not None
        templates.env.globals.update(
            app_mode=app_mode,
            firebase_config=firebase_web_config,
            firebase_enabled=self.firebase_enabled,
            allow_demo_login=allow_demo_login,
        )

    @staticmethod
    def data_error():
        """True si al preparar la pagina fallo la fuente de datos (lo cambia el controller en
        modo microservicios). En memoria y Firebase nunca."""
        return False

    def _render(self, template_name, request, data=None, status_code=200):
        return templates.TemplateResponse(
            request, template_name, {"data": data or {}, "data_error": self.data_error()},
            status_code=status_code)

    # --- Publicas ---
    def get_index_view(self, request: Request, data: dict = None):
        return self._render("index.html", request, data)

    def get_login_view(self, request: Request):
        return self._render("login.html", request, {})

    def get_event_detail_view(self, request: Request, data: dict):
        return self._render("event_detail.html", request, data)

    def get_tienda_view(self, request: Request, data: dict):
        return self._render("tienda.html", request, data)

    def get_merch_view(self, request: Request, data: dict):
        return self._render("merch.html", request, data)

    def get_providers_view(self, request: Request, data: dict):
        return self._render("providers.html", request, data)

    def get_artists_view(self, request: Request, data: dict):
        return self._render("artists.html", request, data)

    def get_artist_detail_view(self, request: Request, data: dict):
        return self._render("artist_detail.html", request, data)

    def get_spaces_view(self, request: Request, data: dict):
        return self._render("spaces.html", request, data)

    def get_space_detail_view(self, request: Request, data: dict):
        return self._render("space_detail.html", request, data)

    def get_not_found_view(self, request: Request, data: dict = None):
        return self._render("not_found.html", request, data, status_code=404)

    def get_unavailable_view(self, request: Request, data: dict = None):
        """503: un microservicio no responde. Sin el aviso de base.html, que diria lo mismo."""
        return templates.TemplateResponse(
            request, "unavailable.html", {"data": data or {}, "data_error": False}, status_code=503)

    # --- Con sesion ---
    def get_dashboard_view(self, request: Request, data: dict):
        return self._render("dashboard.html", request, data)

    def get_my_tickets_view(self, request: Request, data: dict):
        return self._render("my_tickets.html", request, data)

    def get_profile_view(self, request: Request, data: dict):
        return self._render("profile.html", request, data)

    def get_provider_history_view(self, request: Request, data: dict):
        return self._render("provider_history.html", request, data)

    # --- Administrador ---
    def get_admin_view(self, request: Request, data: dict):
        return self._render("admin.html", request, data)

    def get_stats_view(self, request: Request, data: dict):
        return self._render("stats.html", request, data)

    # --- Documentacion de la API (Practica 1.2) ---
    def get_api_docs_view(self, request: Request, data: dict):
        return self._render("api_docs.html", request, data)
