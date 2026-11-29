"""Logica de negocio de las estadisticas de C7 (tag Estadisticas de c7-analitica.yaml).

Todo se calcula con las vistas que construyen los eventos de dominio (impl/proyecciones.py), sin
consultar a otros componentes, y sin datos personales (RN-C7-06)."""
from datetime import date, timedelta

from ..apis.estadsticas_api_base import BaseEstadsticasApi
from ..dao.colecciones import SIN_EVENTO
from ..dao.factory import get_factory
from ..models.event_stats import EventStats
from ..models.product_stats import ProductStats
from ..models.stats_summary import StatsSummary
from .comun import ErrorApi, requerir_rol

GRANULARIDADES = ("day", "week")


def _etiqueta(doc, clave):
    return doc.get("name") or clave


def _espacios_alquilables(docs):
    return [e for doc in docs.values() for e in doc.get("spaces", {}).values() if e.get("rentable") is True]


def _entradas(eventos):
    vendidas = sum(d["tickets_sold"] for d in eventos.values())
    ingresos = round(sum(d["revenue"] for d in eventos.values()), 2)
    por_evento = sorted(({"event": _etiqueta(d, i), "count": d["tickets_sold"], "revenue": round(d["revenue"], 2)}
                         for i, d in eventos.items() if d["tickets_sold"] > 0 or d["revenue"] > 0),
                        key=lambda e: (-e["revenue"], e["event"]))
    abonos = sorted(({"pass": f"{_etiqueta(a, p)} ({_etiqueta(d, i)})", "count": a["sold"]}
                     for i, d in eventos.items() for p, a in d["passes"].items() if a["sold"] > 0),
                    key=lambda a: (-a["count"], a["pass"]))[:5]
    return {"sold": vendidas, "revenue": ingresos,
            "by_status": {"active": vendidas, "cancelled": sum(d["tickets_cancelled"] for d in eventos.values())},
            "by_event": por_evento, "top_passes": abonos}


def _espacios(docs):
    espacios = _espacios_alquilables(docs)
    por_estado = {estado: sum(1 for e in espacios if e["status"] == estado) for estado in ("free", "requested", "rented")}
    total = len(espacios)
    return {"total": total, "by_status": por_estado,
            "occupancy": round(100 * por_estado["rented"] / total, 1) if total else 0.0,
            "rental_revenue": round(sum(e["rental_price"] for e in espacios if e["status"] == "rented"), 2)}


def _merch(productos):
    top = sorted(({"name": _etiqueta(p, i), "units": p["units"]} for i, p in productos.items() if p["units"] > 0),
                 key=lambda p: (-p["units"], p["name"]))[:5]
    return {"orders": sum(p["orders"] for p in productos.values()), "units": sum(p["units"] for p in productos.values()),
            "revenue": round(sum(p["revenue"] for p in productos.values()), 2), "top_products": top}


def _periodo(dia, granularidad):
    """'2026-09-10' -> el mismo dia, o el lunes de su semana si la granularidad es `week`."""
    fecha = date.fromisoformat(dia)
    return (fecha - timedelta(days=fecha.weekday())).isoformat() if granularidad == "week" else dia


class Estadisticas(BaseEstadsticasApi):

    async def get_stats_summary(self, event_id):
        """Con event_id, entradas y espacios se limitan a ese evento. Los pedidos de merchandising no
        llevan evento y los usuarios tampoco: no se pueden atribuir a un evento, asi que el resumen de
        un evento los deja fuera de merch y devuelve el recuento global de usuarios."""
        requerir_rol("admin")
        dao = get_factory().getStatsDAO()
        eventos, espacios = dao.get_all_event_sales(), dao.get_all_space_stats()
        if event_id is not None:
            eventos = {i: d for i, d in eventos.items() if i == event_id}
            espacios = {i: d for i, d in espacios.items() if i == event_id}
        productos = dao.get_all_merch_stats() if event_id is None else {}
        roles = dao.get_user_roles()
        tickets, spaces, merch = _entradas(eventos), _espacios(espacios), _merch(productos)
        return StatsSummary.from_dict({
            "total_revenue": round(tickets["revenue"] + spaces["rental_revenue"] + merch["revenue"], 2),
            "tickets": tickets, "spaces": spaces, "merch": merch,
            "users": {"total": sum(roles.values()), "by_role": roles}})

    async def get_event_stats(self, event_id, granularity):
        requerir_rol("admin")
        granularidad = granularity or "day"
        if granularidad not in GRANULARIDADES:
            raise ErrorApi.datos_no_validos("granularity debe ser 'day' o 'week'.",
                                            {"campos": {"granularity": "Valores admitidos: day, week."}})
        doc = get_factory().getStatsDAO().get_event_sales(event_id)
        if doc is None:
            raise ErrorApi.no_encontrado("No hay estadísticas de ese evento.")
        serie = {}
        for dia, venta in doc["sales_by_day"].items():
            periodo = serie.setdefault(_periodo(dia, granularidad), {"tickets": 0, "revenue": 0.0})
            periodo["tickets"] += venta["tickets"]
            periodo["revenue"] = round(periodo["revenue"] + venta["revenue"], 2)
        cupo = doc["quota_total"]
        return EventStats.from_dict({
            "event_id": event_id, "tickets_sold": doc["tickets_sold"], "tickets_cancelled": doc["tickets_cancelled"],
            "revenue": round(doc["revenue"], 2), "quota_total": cupo,
            "occupancy": round(min(100.0, 100 * doc["tickets_sold"] / cupo), 1) if cupo else None,
            "sales_series": [{"period": p, **serie[p]} for p in sorted(serie)], "updated_at": doc["updated_at"]})

    async def get_merch_stats(self):
        requerir_rol("admin")
        productos = get_factory().getStatsDAO().get_all_merch_stats()
        return [ProductStats.from_dict({"merch_id": i, "name": _etiqueta(p, i), "units": p["units"],
                                        "revenue": round(p["revenue"], 2)})
                for i, p in sorted(productos.items(), key=lambda x: (-x[1]["units"], x[0]))]
