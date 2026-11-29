"""
Proyecciones de C7: como cada evento de dominio cambia las vistas de lectura (RN-C7-01, RN-C7-03).

aplicar(evento, vista) recibe el evento ya validado (modelo `*Event` del YAML) y una Vista (ver
dao/unidad.py): lee y escribe documentos sin saber si debajo hay memoria o Firestore. El DAO de
ingesta llama a aplicar() dentro de la transaccion que tambien guarda processed_events (RN-C7-02), asi
que cada evento cuenta una sola vez.

Reglas comunes:
  - Contadores (ventas, pedidos, usuarios por rol): se suman, y la idempotencia es el event_uuid.
  - Estado (evento, escaleta, abono, espacio, artista): se aplica solo si aggregate_version es mayor que
    la guardada (ADR-17); un mensaje viejo o repetido se descarta.
  - Consistencia eventual (RN-C7-03): si llega un evento de algo que aun no se conoce (una venta de un
    evento que todavia no ha llegado), se crea el documento con lo que se sabe y se completa despues.

Campos que guarda (ademas de los de MODELO_DATOS.md):
  stats_event_sales/{event_id}: name, date, end_date, status, version, tickets_sold (netas: sin las
      canceladas), tickets_cancelled, revenue (neto), quota_total (suma de passes[*].quota),
      passes {pass_id: {name, price, quota, sold, version}}, sales_by_day {YYYY-MM-DD: {tickets, revenue}}
      (ventas brutas por dia de EV-10), slots {slot_id: {artist_id, start, end, status, version}}
      (copia de la escaleta de EV-04/EV-05), updated_at
  stats_spaces/{event_id}: spaces {space_id: {space_type, rentable, price, status, rental_price, rental_id,
      rental_version, version}}; los espacios cuyo evento aun no se conoce estan en "_sin_evento"
  stats_merch/{merch_id}: name, orders, units, revenue, stock_out, stock_version, updated_at
  stats_users/roles: by_role {rol: n}   (solo contadores, sin datos personales, RN-C7-06)
  stats_artists/{artist_id}: musicgenre, status, version
  user_affinity/{user_id}: opt_in, genres {genero: peso}, purchases, version, updated_at

Limitaciones de los eventos (se documentan, no se inventan datos): EV-11 no trae event_id y rechazar una
cancelacion no publica nada, asi que no se puede llevar la cuenta de entradas con cancelacion pendiente;
EV-12 no trae user_id, asi que una cancelacion no resta afinidad.
"""
from datetime import timezone

from ..dao.colecciones import (ROLES_DOC, SIN_EVENTO, STATS_ARTISTS, STATS_EVENT_SALES, STATS_MERCH, STATS_SPACES,
                               STATS_USERS, USER_AFFINITY)


def _valor(x):
    return getattr(x, "value", x)


def _utc(fecha):
    return fecha.astimezone(timezone.utc) if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def _iso(fecha):
    return fecha.isoformat() if fecha is not None else None


# ------------------------------------------------------------------ stats_event_sales

def _evento_nuevo():
    return {"name": None, "date": None, "end_date": None, "status": None, "version": 0,
            "tickets_sold": 0, "tickets_cancelled": 0, "revenue": 0.0, "quota_total": 0, "passes": {},
            "sales_by_day": {}, "slots": {}, "updated_at": None}


def _abono_nuevo():
    return {"name": None, "price": None, "quota": 0, "sold": 0, "version": 0}


def _leer_evento(vista, event_id):
    return {**_evento_nuevo(), **(vista.get(STATS_EVENT_SALES, event_id) or {})}


def _guardar_evento(vista, event_id, doc, evento):
    doc["updated_at"] = _utc(evento.occurred_at).isoformat()
    vista.set(STATS_EVENT_SALES, event_id, doc)


def _evento_de_c2(evento, vista):
    """EV-03 EventoPublicado y EV-15 EventoModificado."""
    d = evento.data
    doc = _leer_evento(vista, d.event_id)
    if evento.aggregate_version <= doc["version"]:
        return
    doc.update(name=d.name, date=_iso(d.var_date), end_date=_iso(d.end_date or d.var_date),
               status=_valor(d.status), version=evento.aggregate_version)
    _guardar_evento(vista, d.event_id, doc, evento)


def _slot_de_c2(evento, vista):
    """EV-04 SlotProgramado y EV-05 SlotModificado: copia de la escaleta (con ella se calculan las
    recomendaciones). El slot viaja completo, asi que sustituye a su copia."""
    d = evento.data
    doc = _leer_evento(vista, d.event_id)
    anterior = doc["slots"].get(d.slot_id)
    if anterior is not None and evento.aggregate_version <= anterior["version"]:
        return
    doc["slots"][d.slot_id] = {"artist_id": d.artist_id, "start": _iso(d.start), "end": _iso(d.end),
                               "status": _valor(d.status), "version": evento.aggregate_version}
    _guardar_evento(vista, d.event_id, doc, evento)


def _abono_actualizado(evento, vista):
    """EV-19: cupo de cada abono; quota_total es la suma de los cupos del evento."""
    d = evento.data
    doc = _leer_evento(vista, d.event_id)
    abono = {**_abono_nuevo(), **doc["passes"].get(d.pass_id, {})}
    if evento.aggregate_version <= abono["version"]:
        return
    abono.update(name=d.name, price=d.price, quota=d.quota, version=evento.aggregate_version)
    doc["passes"][d.pass_id] = abono
    doc["quota_total"] = sum(a["quota"] for a in doc["passes"].values())
    _guardar_evento(vista, d.event_id, doc, evento)


def _entrada_vendida(evento, vista):
    """EV-10: ventas del evento y del abono, serie por dia y afinidad del usuario (si dio consentimiento)."""
    d = evento.data
    doc = _leer_evento(vista, d.event_id)
    doc["tickets_sold"] += 1
    doc["revenue"] = round(doc["revenue"] + d.price, 2)
    dia = doc["sales_by_day"].setdefault(_utc(evento.occurred_at).date().isoformat(), {"tickets": 0, "revenue": 0.0})
    dia["tickets"] += 1
    dia["revenue"] = round(dia["revenue"] + d.price, 2)
    abono = doc["passes"].setdefault(d.pass_id, _abono_nuevo())
    abono["sold"] += 1
    _guardar_evento(vista, d.event_id, doc, evento)

    afinidad = vista.get(USER_AFFINITY, d.user_id)
    if afinidad is not None:                       # solo con consentimiento (RN-C7-05)
        artistas = {s["artist_id"] for s in doc["slots"].values() if s["status"] != "cancelled"}
        for artista in artistas:
            genero = (vista.get(STATS_ARTISTS, artista) or {}).get("musicgenre")
            if genero:
                afinidad["genres"][genero] = afinidad["genres"].get(genero, 0) + 1
        afinidad["purchases"] = afinidad.get("purchases", 0) + 1
        afinidad["updated_at"] = _utc(evento.occurred_at).isoformat()
        vista.set(USER_AFFINITY, d.user_id, afinidad)


def _cancelacion_solicitada(evento, vista):
    """EV-11: no cambia ninguna metrica (no trae event_id y la entrada sigue contando hasta EV-12)."""


def _entrada_cancelada(evento, vista):
    """EV-12: la entrada deja de contar como vendida y sus ingresos se descuentan."""
    d = evento.data
    doc = _leer_evento(vista, d.event_id)
    doc["tickets_sold"] = max(0, doc["tickets_sold"] - 1)
    doc["tickets_cancelled"] += 1
    doc["revenue"] = round(max(0.0, doc["revenue"] - d.price), 2)
    abono = doc["passes"].setdefault(d.pass_id, _abono_nuevo())
    abono["sold"] = max(0, abono["sold"] - 1)
    _guardar_evento(vista, d.event_id, doc, evento)


# ------------------------------------------------------------------ stats_spaces

def _espacio_nuevo():
    return {"space_type": None, "rentable": None, "price": 0.0, "status": "free", "rental_price": 0.0,
            "rental_id": None, "rental_version": 0, "version": 0}


def _buscar_espacio(docs, space_id):
    """Documento (event_id) en el que esta el espacio, o None."""
    return next((clave for clave, doc in docs.items() if space_id in doc.get("spaces", {})), None)


def _guardar_espacios(vista, docs, claves):
    for clave in claves:
        if docs[clave]["spaces"] or clave != SIN_EVENTO:
            vista.set(STATS_SPACES, clave, docs[clave])
        else:
            vista.delete(STATS_SPACES, clave)


def _espacio_con_alquiler(evento, vista, space_id, event_id=None):
    """Documentos, clave del documento y espacio sobre los que cambia un EV-07, EV-08 o EV-09."""
    docs = vista.lista(STATS_SPACES)
    clave = _buscar_espacio(docs, space_id)
    destino = event_id or clave or SIN_EVENTO
    docs.setdefault(destino, {"spaces": {}})
    espacio = {**_espacio_nuevo(), **(docs[clave]["spaces"].pop(space_id) if clave else {})}
    return docs, clave, destino, espacio


def _cambio_de_alquiler(evento, vista, space_id, rental_id, estado, event_id=None, precio=0.0):
    docs, clave, destino, espacio = _espacio_con_alquiler(evento, vista, space_id, event_id)
    mismo = espacio["rental_id"] == rental_id
    obsoleto = mismo and evento.aggregate_version <= espacio["rental_version"]
    de_otro_alquiler = espacio["status"] == "rented" and not mismo and estado != "rented"
    if not (obsoleto or de_otro_alquiler):
        espacio.update(status=estado, rental_id=rental_id, rental_version=evento.aggregate_version,
                       rental_price=precio if estado == "rented" else 0.0)
        if estado == "rented":
            espacio["rentable"] = True
            espacio["price"] = precio or espacio["price"]
    docs[destino]["spaces"][space_id] = espacio
    _guardar_espacios(vista, docs, {destino, clave} - {None})


def _alquiler_solicitado(evento, vista):
    """EV-07: el espacio pasa a `requested`."""
    _cambio_de_alquiler(evento, vista, evento.data.space_id, evento.data.rental_id, "requested")


def _espacio_alquilado(evento, vista):
    """EV-08: el espacio pasa a `rented` y su precio cuenta como ingreso por alquiler."""
    d = evento.data
    _cambio_de_alquiler(evento, vista, d.space_id, d.rental_id, "rented", event_id=d.event_id, precio=d.price)


def _alquiler_rechazado(evento, vista):
    """EV-09: el espacio vuelve a `free`."""
    _cambio_de_alquiler(evento, vista, evento.data.space_id, evento.data.rental_id, "free")


def _espacio_actualizado(evento, vista):
    """EV-18: tipo, precio y si es alquilable (los escenarios no, RN-C4-03). Mantiene su estado."""
    d = evento.data
    docs = vista.lista(STATS_SPACES)
    clave = _buscar_espacio(docs, d.space_id)
    actual = docs[clave]["spaces"].get(d.space_id) if clave else None
    if actual is not None and evento.aggregate_version <= actual["version"]:
        return
    if clave:
        docs[clave]["spaces"].pop(d.space_id)
    docs.setdefault(d.event_id, {"spaces": {}})
    docs[d.event_id]["spaces"][d.space_id] = {**_espacio_nuevo(), **(actual or {}), "space_type": _valor(d.space_type),
                                              "rentable": d.rentable, "price": d.price,
                                              "version": evento.aggregate_version}
    _guardar_espacios(vista, docs, {d.event_id, clave} - {None})


# ------------------------------------------------------------------ stats_merch, usuarios, artistas, afinidad

def _merch_nuevo():
    return {"name": None, "orders": 0, "units": 0, "revenue": 0.0, "stock_out": False,
            "stock_version": 0, "updated_at": None}


def _pedido_realizado(evento, vista):
    """EV-13: un pedido, sus unidades y su importe (precio unitario x cantidad)."""
    d = evento.data
    merch = {**_merch_nuevo(), **(vista.get(STATS_MERCH, d.merch_id) or {})}
    merch["orders"] += 1
    merch["units"] += d.quantity
    merch["revenue"] = round(merch["revenue"] + d.quantity * d.price, 2)
    merch["updated_at"] = _utc(evento.occurred_at).isoformat()
    vista.set(STATS_MERCH, d.merch_id, merch)


def _stock_agotado(evento, vista):
    """EV-14: el producto se ha quedado sin stock."""
    d = evento.data
    merch = {**_merch_nuevo(), **(vista.get(STATS_MERCH, d.merch_id) or {})}
    if evento.aggregate_version <= merch["stock_version"]:
        return
    merch.update(stock_out=True, stock_version=evento.aggregate_version, updated_at=_utc(evento.occurred_at).isoformat())
    vista.set(STATS_MERCH, d.merch_id, merch)


def _roles(vista):
    return vista.get(STATS_USERS, ROLES_DOC) or {"by_role": {}}


def _usuario_registrado(evento, vista):
    """EV-01: un usuario mas de ese rol."""
    doc = _roles(vista)
    rol = _valor(evento.data.role)
    doc["by_role"][rol] = doc["by_role"].get(rol, 0) + 1
    vista.set(STATS_USERS, ROLES_DOC, doc)


def _rol_cambiado(evento, vista):
    """EV-02: un usuario menos del rol anterior y uno mas del nuevo."""
    doc = _roles(vista)
    antes, despues = _valor(evento.data.old_role), _valor(evento.data.new_role)
    doc["by_role"][antes] = max(0, doc["by_role"].get(antes, 0) - 1)
    doc["by_role"][despues] = doc["by_role"].get(despues, 0) + 1
    vista.set(STATS_USERS, ROLES_DOC, doc)


def _artista_actualizado(evento, vista):
    """EV-06: genero y estado del artista."""
    d = evento.data
    actual = vista.get(STATS_ARTISTS, d.artist_id)
    if actual is not None and evento.aggregate_version <= actual["version"]:
        return
    vista.set(STATS_ARTISTS, d.artist_id, {"musicgenre": d.musicgenre, "status": _valor(d.status),
                                           "version": evento.aggregate_version})


def _preferencias_cambiadas(evento, vista):
    """EV-16: con consentimiento se empieza a guardar la afinidad del usuario; sin el, se borra (RN-C7-05)."""
    d = evento.data
    actual = vista.get(USER_AFFINITY, d.user_id)
    if not d.recommendations_opt_in:
        if actual is not None:
            vista.delete(USER_AFFINITY, d.user_id)
        return
    if actual is not None and evento.aggregate_version <= actual.get("version", 0):
        return
    vista.set(USER_AFFINITY, d.user_id, {"opt_in": True, "genres": (actual or {}).get("genres", {}),
                                         "purchases": (actual or {}).get("purchases", 0),
                                         "version": evento.aggregate_version,
                                         "updated_at": _utc(evento.occurred_at).isoformat()})


# EV-01 a EV-16, EV-18 y EV-19 (EV-17 EventoCreado no lo consume C7)
MANEJADORES = {
    "UsuarioRegistrado": _usuario_registrado,
    "RolCambiado": _rol_cambiado,
    "EventoPublicado": _evento_de_c2,
    "SlotProgramado": _slot_de_c2,
    "SlotModificado": _slot_de_c2,
    "ArtistaActualizado": _artista_actualizado,
    "AlquilerSolicitado": _alquiler_solicitado,
    "EspacioAlquilado": _espacio_alquilado,
    "AlquilerRechazado": _alquiler_rechazado,
    "EntradaVendida": _entrada_vendida,
    "CancelacionSolicitada": _cancelacion_solicitada,
    "EntradaCancelada": _entrada_cancelada,
    "PedidoRealizado": _pedido_realizado,
    "StockAgotado": _stock_agotado,
    "EventoModificado": _evento_de_c2,
    "PreferenciasPrivacidadCambiadas": _preferencias_cambiadas,
    "EspacioActualizado": _espacio_actualizado,
    "AbonoActualizado": _abono_actualizado,
}


def aplicar(evento, vista):
    MANEJADORES[evento.type](evento, vista)
