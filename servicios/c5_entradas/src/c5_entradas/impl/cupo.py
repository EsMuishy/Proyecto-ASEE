"""Reparto del cupo de un abono en fragmentos (ADR-18)."""
from .comun import ErrorApi

FRAGMENTOS = 20


def repartir(total, partes=FRAGMENTOS):
    """Reparte total en `partes` enteros lo mas iguales posible (igual que migrar_firebase.py)."""
    return [total // partes + (1 if i < total % partes else 0) for i in range(partes)]


def vendidas(shards):
    return sum(int(s.get("sold") or 0) for s in shards.values())


def redistribuir(shards, nueva_quota):
    """Nuevo sub-cupo de cada fragmento: lo vendido en el + un reparto igualado de las plazas
    libres. Ningun fragmento queda con un sub-cupo menor que su sold (YAML de updatePass)."""
    ya_vendidas = vendidas(shards)
    if nueva_quota < ya_vendidas:
        raise ErrorApi.conflicto("La nueva quota es menor que las entradas vendidas.", {"sold": ya_vendidas})
    ids = sorted(shards, key=lambda s: (len(s), s))          # "2" antes que "10"
    libres = repartir(nueva_quota - ya_vendidas, len(ids))
    return {sid: int(shards[sid].get("sold") or 0) + extra for sid, extra in zip(ids, libres)}
