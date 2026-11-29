"""Pruebas de la logica de negocio de C6 con los datos de prueba en memoria."""
from c6_merchandising.dao.factory import get_factory
from c6_merchandising.impl.comun import crear_token


def como(user_id, role):
    return {"Authorization": f"Bearer {crear_token(user_id, role)}"}


ADMIN = como("u_admin", "admin")
CLIENTE = como("demo_client", "client")
OTRO = como("u_otro", "client")
PROVEEDOR = como("u_prov", "provider")


def nuevo_producto(client, stock=10, **extra):
    cuerpo = {"name": "Producto de prueba", "category": "accesorio", "price": 10.0, "stock": stock, **extra}
    r = client.post("/api/v1/merch", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    return r.json()


def eventos():
    return get_factory().getOutboxDAO().get_events()


# ------------------------------------------------------------------ Productos

def test_listar_productos_publico_en_orden(client):
    r = client.get("/api/v1/merch")
    assert r.status_code == 200
    ids = [p["merch_id"] for p in r.json()]
    assert ids[:8] == [f"merch{n}" for n in range(1, 9)]
    assert "version" not in r.json()[0]


def test_filtros_y_paginacion(client):
    ropa = client.get("/api/v1/merch?category=ropa").json()
    assert {p["merch_id"] for p in ropa} >= {"merch1", "merch3"}
    assert all(p["category"] == "ropa" for p in ropa)
    assert [p["merch_id"] for p in client.get("/api/v1/merch?limit=2&offset=1").json()] == ["merch2", "merch3"]
    assert client.get("/api/v1/merch?category=comida").status_code == 400
    assert client.get("/api/v1/merch?limit=0").status_code == 400


def test_solo_con_stock(client):
    agotado = nuevo_producto(client, stock=0)
    ids = [p["merch_id"] for p in client.get("/api/v1/merch?in_stock=true&limit=100").json()]
    assert agotado["merch_id"] not in ids
    assert agotado["merch_id"] in [p["merch_id"] for p in client.get("/api/v1/merch?limit=100").json()]


def test_ver_producto_y_404(client):
    assert client.get("/api/v1/merch/merch2").json()["name"] == "Vinilo Recopilatorio"
    r = client.get("/api/v1/merch/no_existe")
    assert r.status_code == 404
    assert r.json() == {"success": False, "code": "NOT_FOUND", "error": "No existe el producto."}


def test_crear_producto_solo_admin(client):
    cuerpo = {"name": "Pulsera", "category": "accesorio", "price": 5.0, "stock": 40}
    assert client.post("/api/v1/merch", json=cuerpo).status_code == 401
    assert client.post("/api/v1/merch", json=cuerpo, headers=CLIENTE).status_code == 403
    r = client.post("/api/v1/merch", json=cuerpo, headers=ADMIN)
    assert r.status_code == 201
    assert r.json()["merch_id"].startswith("merch_") and r.json()["stock"] == 40
    assert client.get(f"/api/v1/merch/{r.json()['merch_id']}").status_code == 200


def test_crear_producto_validaciones(client):
    base = {"name": "X", "category": "ropa", "price": 5.0, "stock": 1}
    assert client.post("/api/v1/merch", json={**base, "stock": -1}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/merch", json={**base, "price": -2}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/merch", json={**base, "category": "comida"}, headers=ADMIN).status_code == 400
    assert client.post("/api/v1/merch", json={**base, "name": "   "}, headers=ADMIN).status_code == 400
    r = client.post("/api/v1/merch", json={"name": "Sin precio", "category": "ropa", "stock": 1}, headers=ADMIN)
    assert r.status_code == 400 and r.json()["code"] == "VALIDATION_ERROR"


def test_modificar_producto(client):
    p = nuevo_producto(client)
    r = client.patch(f"/api/v1/merch/{p['merch_id']}", json={"price": 22.5}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["price"] == 22.5 and r.json()["stock"] == 10
    assert client.patch(f"/api/v1/merch/{p['merch_id']}", json={}, headers=ADMIN).status_code == 400
    assert client.patch(f"/api/v1/merch/{p['merch_id']}", json={"name": None}, headers=ADMIN).status_code == 400
    assert client.patch(f"/api/v1/merch/{p['merch_id']}", json={"price": 1}, headers=CLIENTE).status_code == 403
    assert client.patch("/api/v1/merch/no_existe", json={"price": 1}, headers=ADMIN).status_code == 404


def test_borrar_producto(client):
    p = nuevo_producto(client)
    assert client.delete(f"/api/v1/merch/{p['merch_id']}", headers=CLIENTE).status_code == 403
    r = client.delete(f"/api/v1/merch/{p['merch_id']}", headers=ADMIN)
    assert r.status_code == 204 and r.content == b""
    assert client.get(f"/api/v1/merch/{p['merch_id']}").status_code == 404
    assert client.delete(f"/api/v1/merch/{p['merch_id']}", headers=ADMIN).status_code == 404


# ------------------------------------------------------------------ Stock

def test_ajustar_stock(client):
    p = nuevo_producto(client, stock=5)
    url = f"/api/v1/merch/{p['merch_id']}/stock"
    assert client.post(url, json={"delta": 50, "reason": "Reposición"}, headers=ADMIN).json()["stock"] == 55
    assert client.post(url, json={"delta": -5}, headers=ADMIN).json()["stock"] == 50
    assert client.post(url, json={"delta": 0}, headers=ADMIN).status_code == 400
    assert client.post(url, json={"delta": 1}, headers=CLIENTE).status_code == 403
    assert client.post("/api/v1/merch/no_existe/stock", json={"delta": 1}, headers=ADMIN).status_code == 404


def test_stock_nunca_negativo(client):
    p = nuevo_producto(client, stock=3)
    r = client.post(f"/api/v1/merch/{p['merch_id']}/stock", json={"delta": -4}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["details"] == {"stock": 3}
    assert client.get(f"/api/v1/merch/{p['merch_id']}").json()["stock"] == 3


def test_agotar_por_ajuste_publica_ev14_una_vez(client):
    p = nuevo_producto(client, stock=2)
    url = f"/api/v1/merch/{p['merch_id']}/stock"
    antes = len(eventos())
    client.post(url, json={"delta": -2, "reason": "Merma"}, headers=ADMIN)
    [ev] = eventos()[antes:]
    assert ev["type"] == "StockAgotado" and ev["source"] == "C6"
    assert ev["aggregate_id"] == p["merch_id"] and ev["aggregate_version"] == 2
    assert ev["data"] == {"merch_id": p["merch_id"]}
    # Reponer no publica nada; volver a agotarlo, si.
    client.post(url, json={"delta": 1}, headers=ADMIN)
    client.post(url, json={"delta": -1}, headers=ADMIN)
    assert [e["type"] for e in eventos()[antes:]] == ["StockAgotado", "StockAgotado"]


# ------------------------------------------------------------------ Pedidos

def test_pedido_descuenta_stock_y_publica_ev13(client):
    p = nuevo_producto(client, stock=10, price=12.5)
    antes = len(eventos())
    r = client.post("/api/v1/orders", json={"merch_id": p["merch_id"], "quantity": 3}, headers=CLIENTE)
    assert r.status_code == 201
    pedido = r.json()
    assert pedido["user_id"] == "demo_client" and pedido["merch_name"] == "Producto de prueba"
    assert pedido["price"] == 12.5 and pedido["quantity"] == 3 and pedido["total"] == 37.5
    assert pedido["order_id"].startswith("ord_")
    assert client.get(f"/api/v1/merch/{p['merch_id']}").json()["stock"] == 7
    [ev] = eventos()[antes:]
    assert ev["type"] == "PedidoRealizado" and ev["aggregate_id"] == pedido["order_id"]
    assert ev["data"] == {"order_id": pedido["order_id"], "user_id": "demo_client",
                          "merch_id": p["merch_id"], "quantity": 3, "price": 12.5}


def test_pedido_que_agota_publica_ev13_y_ev14(client):
    p = nuevo_producto(client, stock=2)
    antes = len(eventos())
    r = client.post("/api/v1/orders", json={"merch_id": p["merch_id"], "quantity": 2}, headers=CLIENTE)
    assert r.status_code == 201
    assert [e["type"] for e in eventos()[antes:]] == ["PedidoRealizado", "StockAgotado"]


def test_pedido_sin_stock_suficiente_no_escribe_nada(client):
    p = nuevo_producto(client, stock=1)
    antes_eventos = len(eventos())
    antes_pedidos = len(client.get("/api/v1/orders/me", headers=CLIENTE).json())
    r = client.post("/api/v1/orders", json={"merch_id": p["merch_id"], "quantity": 2}, headers=CLIENTE)
    assert r.status_code == 409 and r.json()["error"] == "Stock insuficiente."
    assert client.get(f"/api/v1/merch/{p['merch_id']}").json()["stock"] == 1
    assert len(eventos()) == antes_eventos
    assert len(client.get("/api/v1/orders/me", headers=CLIENTE).json()) == antes_pedidos


def test_pedido_validaciones_y_roles(client):
    cuerpo = {"merch_id": "merch1", "quantity": 1}
    assert client.post("/api/v1/orders", json=cuerpo).status_code == 401
    assert client.post("/api/v1/orders", json=cuerpo, headers=ADMIN).status_code == 403       # RN-C6-03
    assert client.post("/api/v1/orders", json=cuerpo, headers=PROVEEDOR).status_code == 403
    assert client.post("/api/v1/orders", json={**cuerpo, "quantity": 0}, headers=CLIENTE).status_code == 400  # RN-C6-01
    assert client.post("/api/v1/orders", json={**cuerpo, "quantity": 21}, headers=CLIENTE).status_code == 400
    r = client.post("/api/v1/orders", json={"merch_id": "no_existe", "quantity": 1}, headers=CLIENTE)
    assert r.status_code == 404 and r.json()["error"] == "El producto no existe."


def test_mis_pedidos_y_ver_pedido(client):
    mio = client.post("/api/v1/orders", json={"merch_id": "merch4", "quantity": 1}, headers=CLIENTE).json()
    client.post("/api/v1/orders", json={"merch_id": "merch4", "quantity": 1}, headers=OTRO)
    mios = client.get("/api/v1/orders/me", headers=CLIENTE).json()
    assert all(o["user_id"] == "demo_client" for o in mios)
    assert mios[0]["order_id"] == mio["order_id"]            # el mas reciente primero
    assert "ord_demo1" in [o["order_id"] for o in mios]
    url = f"/api/v1/orders/{mio['order_id']}"
    assert client.get(url, headers=CLIENTE).status_code == 200
    assert client.get(url, headers=ADMIN).status_code == 200
    assert client.get(url, headers=OTRO).status_code == 403
    assert client.get("/api/v1/orders/no_existe", headers=ADMIN).status_code == 404
    assert client.get("/api/v1/orders/me", headers=ADMIN).status_code == 403


def test_listar_todos_los_pedidos_admin(client):
    p = nuevo_producto(client)
    client.post("/api/v1/orders", json={"merch_id": p["merch_id"], "quantity": 1}, headers=CLIENTE)
    client.post("/api/v1/orders", json={"merch_id": p["merch_id"], "quantity": 2}, headers=OTRO)
    assert client.get("/api/v1/orders", headers=CLIENTE).status_code == 403
    del_producto = client.get(f"/api/v1/orders?merch_id={p['merch_id']}", headers=ADMIN).json()
    assert [o["quantity"] for o in del_producto] == [2, 1]
    assert len(client.get("/api/v1/orders?limit=1", headers=ADMIN).json()) == 1
