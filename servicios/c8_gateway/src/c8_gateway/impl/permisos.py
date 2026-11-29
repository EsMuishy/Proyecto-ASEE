"""
Matriz de permisos de los microservicios C1-C7, leida de su YAML (x-roles).

El encaminamiento (impl/encaminamiento.py) la usa para decidir, antes de reenviar una peticion a
/api/v1/cN/..., si hace falta sesion, que roles la pueden hacer y si la operacion es de uso interno
(x-internal-subsonic) y por tanto no se publica a traves del gateway.

Se lee con un analizador minimo en vez de con PyYAML para no anadir una dependencia: los openapi.yaml de
cada microservicio tienen siempre el mismo formato (rutas a 2 espacios, metodos a 4, x-roles a 6). Las
pruebas (tests/test_logica_c8.py) lo comprueban con los YAML reales.
"""
import os
import re
from functools import lru_cache
from pathlib import Path

_SERVICIOS = Path(os.environ.get("SUBSONIC_DIR_SERVICIOS") or Path(__file__).resolve().parents[4])
_RUTA = re.compile(r"^  (/\S*):\s*$")
_METODO = re.compile(r"^    (get|post|put|patch|delete):\s*$")
_ROLES = re.compile(r"^      x-roles:\s*(?:\[(.*)\])?\s*$")
_ROL = re.compile(r"^      - (\S+)\s*$")
_INTERNO = re.compile(r"^      x-internal-subsonic:\s*true\s*$")


def leer_permisos(texto):
    """{(METODO, ruta): {"roles": (..) o None si es publica, "interno": bool}} de un openapi.yaml."""
    operaciones, actual, leyendo_roles, en_paths, ruta = {}, None, False, False, None
    for linea in texto.splitlines():
        if linea.startswith("paths:"):
            en_paths = True
            continue
        if not en_paths:
            continue
        if linea and not linea.startswith(" "):
            break                                          # empieza otra seccion (components:)
        if leyendo_roles:
            rol = _ROL.match(linea)
            if rol:
                actual["roles"] = actual["roles"] + (rol.group(1),)
                continue
            leyendo_roles = False
        if (m := _RUTA.match(linea)):
            ruta, actual = m.group(1), None
        elif ruta and (m := _METODO.match(linea)):
            actual = operaciones[(m.group(1).upper(), ruta)] = {"roles": None, "interno": False}
        elif actual is not None and (m := _ROLES.match(linea)):
            if m.group(1) is not None:
                actual["roles"] = tuple(r.strip() for r in m.group(1).split(",") if r.strip())
            else:
                actual["roles"], leyendo_roles = (), True
        elif actual is not None and _INTERNO.match(linea):
            actual["interno"] = True
    return operaciones


@lru_cache(maxsize=None)
def permisos(codigo):
    """Permisos del microservicio `codigo` (c1..c7), o None si no se encuentra su openapi.yaml."""
    for fichero in sorted(_SERVICIOS.glob(f"{codigo}_*/openapi.yaml")):
        return leer_permisos(fichero.read_text(encoding="utf-8"))
    return None


def buscar_operacion(codigo, metodo, ruta):
    """La operacion del microservicio que atiende `metodo ruta` (ruta como /events/ev1/slots), o None.
    Si varias plantillas encajan (/users/me y /users/{id}) gana la que tiene mas partes fijas."""
    operaciones = permisos(codigo)
    if operaciones is None:
        return None
    partes = ruta.strip("/").split("/")
    candidatas = []
    for (m, plantilla), datos in operaciones.items():
        trozos = plantilla.strip("/").split("/")
        if m == metodo.upper() and len(trozos) == len(partes) and all(
                t.startswith("{") or t == p for t, p in zip(trozos, partes)):
            candidatas.append((sum(t.startswith("{") for t in trozos), datos))
    return min(candidatas, key=lambda c: c[0])[1] if candidatas else None
