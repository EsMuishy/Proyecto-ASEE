"""Pruebas de los DAO de Firebase de C6 con el Firestore falso (sin red ni clave de servicio)."""
import pytest

from c6_merchandising.dao.factory import set_factory
from c6_merchandising.dao.firebase.firebaseDAOFactory import FirebaseDAOFactory
from c6_merchandising.impl.comun import crear_token
from firestore_falso import ConectorFalso

ADMIN = {"Authorization": f"Bearer {crear_token('u_admin', 'admin')}"}
CLIENTE = {"Authorization": f"Bearer {crear_token('uid_cliente', 'client')}"}


@pytest.fixture
def db():
    conector = ConectorFalso()
    # Producto y pedido tal y como los guardaba PI (con la migracion ya aplicada al producto)
    conector.coleccion("merch").document("merch1").set({
        "name": "Camiseta Subsonic 2026", "price": 25, "image": "", "description": "",
        "category": "ropa", "stock": 3, "merch_id": "merch1", "version": 1})
    conector.coleccion("merch").document("merch2").set({
        "name": "Vinilo", "price": 32.0, "image": "https://picsum.photos/seed/vinyl/400/400",
        "description": "LP", "category": "vinilo", "stock": 60})                   # sin migrar
    conector.coleccion("merch_orders").document("pi_order").set({
        "user_id": "uid_cliente", "merch_id": "merch2", "merch_name": "Vinilo", "price": 32.0,
        "quantity": 1, "purchase_date": "2026-09-01 18:30:00"})                      # sin total ni version
    set_factory(FirebaseDAOFactory(conector))
    yield conector.db.datos
    set_factory(None)


def outbox(datos):
    return [v for k, v in datos.items() if k.startswith("outbox_c6/")]


def test_lee_productos_y_pedidos_de_pi(client, db):
    m1 = client.get("/api/v1/merch/merch1").json()
    assert m1["price"] == 25.0 and m1["image"] is None and m1["description"] is None
    assert [p["merch_id"] for p in client.get("/api/v1/merch").json()] == ["merch1", "merch2"]
    [pedido] = client.get("/api/v1/orders/me", headers=CLIENTE).json()
    assert pedido["total"] == 32.0 and pedido["purchase_date"].startswith("2026-09-01T18:30:00")


def test_pedido_en_una_transaccion(client, db):
    r = client.post("/api/v1/orders", json={"merch_id": "merch1", "quantity": 3}, headers=CLIENTE)
    assert r.status_code == 201
    order_id = r.json()["order_id"]
    assert db["merch/merch1"]["stock"] == 0 and db["merch/merch1"]["version"] == 2
    assert db[f"merch_orders/{order_id}"]["total"] == 75.0 and db[f"merch_orders/{order_id}"]["version"] == 1
    assert sorted(e["type"] for e in outbox(db)) == ["PedidoRealizado", "StockAgotado"]


def test_sin_stock_no_escribe_nada(client, db):
    antes = dict(db)
    r = client.post("/api/v1/orders", json={"merch_id": "merch1", "quantity": 4}, headers=CLIENTE)
    assert r.status_code == 409
    assert db == antes


def test_crear_modificar_y_borrar(client, db):
    nuevo = client.post("/api/v1/merch", json={"name": "Gorra", "category": "accesorio", "price": 18.0, "stock": 5},
                        headers=ADMIN).json()
    ruta = f"merch/{nuevo['merch_id']}"
    assert db[ruta]["version"] == 1 and db[ruta]["stock"] == 5
    client.patch(f"/api/v1/merch/{nuevo['merch_id']}", json={"price": 15.0}, headers=ADMIN)
    assert db[ruta]["price"] == 15.0 and db[ruta]["version"] == 2
    # Un producto de PI sin version tambien se puede modificar
    client.patch("/api/v1/merch/merch2", json={"name": "Vinilo 2026"}, headers=ADMIN)
    assert db["merch/merch2"]["name"] == "Vinilo 2026" and db["merch/merch2"]["version"] == 2
    assert client.delete(f"/api/v1/merch/{nuevo['merch_id']}", headers=ADMIN).status_code == 204
    assert ruta not in db


def test_ajuste_de_stock_y_ev14(client, db):
    r = client.post("/api/v1/merch/merch1/stock", json={"delta": -3, "reason": "Merma"}, headers=ADMIN)
    assert r.status_code == 200 and db["merch/merch1"]["stock"] == 0
    [ev] = outbox(db)
    assert ev["type"] == "StockAgotado" and ev["aggregate_version"] == 2
    assert client.post("/api/v1/merch/merch1/stock", json={"delta": -1}, headers=ADMIN).status_code == 409
    assert len(outbox(db)) == 1


def test_pedidos_filtrados_por_producto(client, db):
    client.post("/api/v1/orders", json={"merch_id": "merch1", "quantity": 1}, headers=CLIENTE)
    pedidos = client.get("/api/v1/orders?merch_id=merch2", headers=ADMIN).json()
    assert [o["order_id"] for o in pedidos] == ["pi_order"]
    assert len(client.get("/api/v1/orders", headers=ADMIN).json()) == 2
