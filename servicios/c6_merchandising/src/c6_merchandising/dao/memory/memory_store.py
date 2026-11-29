"""
Datos de prueba de C6 en memoria (modo demo). Son los mismos productos que el modo demo de
Subsonic (subsonic/model/dao/memory/memory_store.py), con los campos de c6-merchandising.yaml.
"""


def _producto(n, name, price, seed, description, category, stock):
    return {"merch_id": f"merch{n}", "name": name, "category": category, "price": price, "stock": stock,
            "description": description, "image": f"https://picsum.photos/seed/{seed}/400/400", "version": 1}


# Cada producto guarda ademas su version (ADR-17), que no sale en la API.
MERCH = {m["merch_id"]: m for m in [
    _producto(1, "Camiseta Subsonic 2026", 25.0, "tshirt", "Camiseta oficial del festival, algodón orgánico.", "ropa", 120),
    _producto(2, "Vinilo Recopilatorio", 32.0, "vinyl", "LP con los temas de los artistas del cartel.", "vinilo", 60),
    _producto(3, "Sudadera Neon", 45.0, "hoodie", "Sudadera con estampado neón del logo Subsonic.", "ropa", 80),
    _producto(4, "Gorra Bordada", 18.0, "cap", "Gorra negra con el logo Subsonic bordado.", "accesorio", 150),
    _producto(5, "Tote Bag Festival", 12.0, "totebag", "Bolsa de tela resistente con el cartel del año.", "accesorio", 200),
    _producto(6, "Riñonera Rave", 22.0, "bumbag", "Riñonera impermeable, perfecta para el festival.", "accesorio", 90),
    _producto(7, "Set de Pegatinas", 6.0, "stickers", "Pack de 10 pegatinas holográficas Subsonic.", "accesorio", 300),
    _producto(8, "Botella Reutilizable", 15.0, "bottle", "Botella de acero inoxidable de 750 ml.", "accesorio", 110),
]}

# Un pedido de ejemplo para que el listado del admin y "mis pedidos" no salgan vacios.
ORDERS = {
    "ord_demo1": {"order_id": "ord_demo1", "user_id": "demo_client", "merch_id": "merch1",
                  "merch_name": "Camiseta Subsonic 2026", "price": 25.0, "quantity": 2, "total": 50.0,
                  "purchase_date": "2026-09-10T12:05:00+00:00", "version": 1},
}

# outbox_c6: eventos pendientes de publicar (ADR-13).
OUTBOX = []
