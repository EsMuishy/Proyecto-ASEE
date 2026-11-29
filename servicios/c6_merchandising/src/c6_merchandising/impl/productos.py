"""Logica de negocio de los productos de C6 (tag Productos de c6-merchandising.yaml)."""
import re
import uuid

from ..apis.productos_api_base import BaseProductosApi
from ..dao.factory import get_factory
from ..dao.interfaceMerchDAO import StockInsuficiente
from ..models.merch_item import MerchItem
from .comun import ErrorApi, requerir_rol
from .eventos import si_se_agota

OBLIGATORIOS = ("name", "category", "price")   # no se pueden dejar a null con PATCH


def orden_natural(merch_id):
    """merch2 antes que merch10."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", merch_id)]


def paginar(lista, limit, offset):
    inicio = offset or 0
    return lista[inicio:inicio + (limit or 50)]


def buscar_producto(merch_id):
    item = get_factory().getMerchDAO().get_merch(merch_id)
    if item is None:
        raise ErrorApi.no_encontrado("No existe el producto.")
    return item


class Productos(BaseProductosApi):

    async def list_merch(self, category, in_stock, limit, offset):
        productos = get_factory().getMerchDAO().get_all_merch()
        if category:
            productos = [p for p in productos if p.category == category]
        if in_stock:
            productos = [p for p in productos if p.stock > 0]
        productos.sort(key=lambda p: orden_natural(p.merch_id))
        return paginar(productos, limit, offset)

    async def get_merch(self, merch_id):
        return buscar_producto(merch_id)

    async def create_merch(self, merch_create):
        requerir_rol("admin")
        if not merch_create.name.strip():
            raise ErrorApi.datos_no_validos("El nombre no puede estar vacío.", {"campos": {"name": "Obligatorio."}})
        item = MerchItem(merch_id=f"merch_{uuid.uuid4().hex[:8]}", **merch_create.model_dump())
        get_factory().getMerchDAO().create_merch(item)
        return item

    async def update_merch(self, merch_id, merch_update):
        requerir_rol("admin")
        cambios = merch_update.model_dump(exclude_unset=True, mode="json")
        if not cambios:
            raise ErrorApi.datos_no_validos("Indica al menos un campo que modificar.")
        nulos = [campo for campo in OBLIGATORIOS if campo in cambios and cambios[campo] is None]
        if nulos or ("name" in cambios and not str(cambios["name"]).strip()):
            campos = {campo: "No puede estar vacío." for campo in nulos or ["name"]}
            raise ErrorApi.datos_no_validos("Hay campos obligatorios vacíos.", {"campos": campos})
        item = get_factory().getMerchDAO().update_merch(merch_id, cambios)
        if item is None:
            raise ErrorApi.no_encontrado("No existe el producto.")
        return item

    async def delete_merch(self, merch_id):
        requerir_rol("admin")
        if not get_factory().getMerchDAO().delete_merch(merch_id):
            raise ErrorApi.no_encontrado("No existe el producto.")

    async def adjust_stock(self, merch_id, adjust_stock_request):
        requerir_rol("admin")
        delta = adjust_stock_request.delta
        if delta == 0:
            raise ErrorApi.datos_no_validos("delta tiene que ser distinto de 0.", {"campos": {"delta": "No puede ser 0."}})
        try:
            item = get_factory().getMerchDAO().adjust_stock(merch_id, delta, si_se_agota)
        except StockInsuficiente as e:
            raise ErrorApi.conflicto("El ajuste dejaría el stock en negativo.", {"stock": e.disponible})
        if item is None:
            raise ErrorApi.no_encontrado("No existe el producto.")
        return item
