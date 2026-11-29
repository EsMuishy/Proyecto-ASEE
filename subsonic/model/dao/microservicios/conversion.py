"""
Conversiones de lo que devuelve C8 al formato que espera la web de PI
(el mismo que devuelven los DAO de memoria y de Firebase).
"""
from datetime import datetime

# Campo identificador de cada recurso en la API -> PI lo llama siempre "id".
IDS = ("event_id", "artist_id", "space_id", "merch_id", "pass_id", "song_id",
       "user_id", "ticket_id", "order_id", "genre_id", "rental_id")
FECHAS = ("purchase_date", "requested_at", "resolved_at", "created_at")


def con_id(d, campo):
    """Copia el diccionario y añade "id" con el valor de `campo` (se mantiene el original)."""
    if not d:
        return {}
    out = dict(d)
    out["id"] = d.get(campo)
    return out


def fecha(valor):
    """'2026-09-01T16:30:00Z' -> '2026-09-01 18:30:00' (hora local). Si no se entiende, igual."""
    if not valor or not isinstance(valor, str) or "T" not in valor:
        return valor
    try:
        return (datetime.fromisoformat(valor.replace("Z", "+00:00"))
                .astimezone().strftime("%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return valor


def fechas(d):
    for k in FECHAS:
        if k in d:
            d[k] = fecha(d[k])
    return d


# ------------------------------------------------------------------ géneros
_generos = {}


def cargar_generos(pedir):
    """Carga {genre_id: description} de C3 (via C8) la primera vez que se necesita."""
    if not _generos:
        status, datos = pedir("GET", "/c3/genres")
        if status == 200 and isinstance(datos, list):
            _generos.update({g.get("genre_id"): g.get("description") for g in datos})
    return _generos


def nombre_genero(genre_id, generos):
    """'techno' -> 'Techno'. Si C3 no ha dado los géneros, el id con mayúscula."""
    if not genre_id:
        return genre_id
    return generos.get(genre_id) or genre_id.replace("_", " ").capitalize()


def olvidar_generos():
    _generos.clear()
