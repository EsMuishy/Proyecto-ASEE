"""
migrar_firebase.py — Prepara la base de datos Firestore de Subsonic (la de PI) para los
microservicios de la Práctica 2: añade los campos y documentos nuevos que piden los YAML.

Uso (desde la raiz del repositorio, con el entorno de servicios activado):
    python servicios/migrar_firebase.py              # SIMULACION: dice lo que haria, no escribe nada
    python servicios/migrar_firebase.py --aplicar    # escribe los cambios
    python servicios/migrar_firebase.py --aplicar --cupo 800

Reglas, para no romper la aplicacion de PI (subsonic/), que usa la misma base de datos:
  - Solo AÑADE: nunca borra documentos ni cambia un campo que ya tenga valor.
  - Es idempotente: si se ejecuta dos veces, la segunda no hace nada.
  - Las colecciones que ya no usa nadie (bands, sponsors) se dejan como estan.

Que hace (detalle en servicios/MODELO_DATOS.md):
  C1 users          role, recommendations_opt_in, created_at, photo_url y version si faltan
  C2 events         status (published, o finished si ya paso), end_date (= date) y version
  C3 artists        status = active y version
  C3 musicgenre     genre_id (el identificador que usa la API)
  C4 spaces         capacity = null, rented_by = "" y version
  C4 rentals        una solicitud por cada espacio requested o rented que no la tenga
  C4 event_refs_c4  replica de los eventos de C2
  C5 passes         quota (--cupo, 500 por defecto) y sus 20 fragmentos en passes/{id}/shards
  C5 tickets        status, event_date y shard_id si faltan
  C5 event_refs_c5  replica de los eventos de C2
  C6 merch          version
  C6 merch_orders   total (= price x quantity) y version

Usa la misma clave que Subsonic (subsonic/model/dao/firebase/credentials.json) o la indicada
en SUBSONIC_FIREBASE_CREDENTIALS.
"""
import argparse
import json
import os
import sys
import uuid
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
CREDENCIALES = os.environ.get("SUBSONIC_FIREBASE_CREDENTIALS") or os.path.join(
    HERE, "..", "subsonic", "model", "dao", "firebase", "credentials.json")

FRAGMENTOS = 20                       # ADR-18: el cupo de cada abono se reparte en 20 fragmentos
NO_SE_USAN = ("bands", "sponsors")    # restos antiguos: ni PI ni los YAML los usan

ESTADOS_EVENTO = {"draft", "published", "finished"}
ESTADOS_ESPACIO = {"free", "requested", "rented"}
TIPOS_ESPACIO = {"escenario", "food truck", "bebida", "merchandising", "entretenimiento", "vip", "camping"}
ESTADOS_ENTRADA = {"active", "cancellation_requested", "cancelled"}
CATEGORIAS_MERCH = {"ropa", "vinilo", "accesorio"}
ROLES = {"client", "provider", "admin"}


class Plan:
    """Lista de escrituras pendientes y avisos, agrupados por coleccion para el informe."""

    def __init__(self):
        self.escrituras = []      # (DocumentReference, dict, crear)
        self.resumen = {}         # coleccion -> {descripcion: numero}
        self.avisos = []

    def anotar(self, coleccion, descripcion):
        cuenta = self.resumen.setdefault(coleccion, {})
        cuenta[descripcion] = cuenta.get(descripcion, 0) + 1

    def completar(self, coleccion, doc, datos, valores):
        """Añade a doc los campos de `valores` que no tiene. Devuelve los añadidos."""
        nuevos = {campo: valor for campo, valor in valores.items() if campo not in datos}
        if nuevos:
            self.escrituras.append((doc.reference, nuevos, False))
            self.anotar(coleccion, "añadir " + ", ".join(sorted(nuevos)))
            datos.update(nuevos)
        return nuevos

    def crear(self, coleccion, referencia, datos, descripcion):
        self.escrituras.append((referencia, datos, True))
        self.anotar(coleccion, descripcion)

    def avisar(self, texto):
        self.avisos.append(texto)


def ahora():
    return datetime.now(timezone.utc).isoformat()


def leer(db, coleccion):
    """Lista de (DocumentSnapshot, dict) de una coleccion."""
    return [(doc, doc.to_dict() or {}) for doc in db.collection(coleccion).stream()]


def fecha(texto):
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def raros(plan, coleccion, campo, documentos, validos):
    """Avisa de los valores de un campo que no estan en el enum del YAML."""
    for doc, datos in documentos:
        valor = datos.get(campo)
        if valor is not None and valor not in validos:
            plan.avisar(f"{coleccion}/{doc.id}: {campo} = {valor!r} no es un valor valido "
                        f"({', '.join(sorted(validos))}). Corrigelo a mano en la consola.")


# ---------------------------------------------------------------- C1 Usuarios

def migrar_c1(db, plan):
    usuarios = leer(db, "users")
    for doc, datos in usuarios:
        plan.completar("users", doc, datos, {
            "user_id": doc.id, "role": "client", "recommendations_opt_in": False,
            "created_at": ahora(), "photo_url": None, "version": 1})
    raros(plan, "users", "role", usuarios, ROLES)


# ---------------------------------------------------------------- C2 Escaleta

def migrar_c2(db, plan):
    """Devuelve los eventos ya completados, para construir las replicas de C4 y C5."""
    hoy = date.today()
    eventos = leer(db, "events")
    for doc, datos in eventos:
        inicio = fecha(datos.get("date"))
        if inicio is None:
            plan.avisar(f"events/{doc.id}: date = {datos.get('date')!r} no tiene formato YYYY-MM-DD.")
        estado = "finished" if inicio and inicio < hoy else "published"
        plan.completar("events", doc, datos, {"status": estado, "end_date": datos.get("date"), "version": 1})
    raros(plan, "events", "status", eventos, ESTADOS_EVENTO)
    return eventos


def replica_eventos(db, plan, coleccion, eventos):
    """event_refs de C4 y C5 (ADR-10): copia minima de cada evento, mantenida luego con EV-17/03/15."""
    existentes = {doc.id for doc in db.collection(coleccion).stream()}
    for doc, datos in eventos:
        if doc.id in existentes:
            continue
        plan.crear(coleccion, db.collection(coleccion).document(doc.id), {
            "event_id": doc.id, "name": datos.get("name"), "date": datos.get("date"),
            "end_date": datos.get("end_date"), "location": datos.get("location"),
            "status": datos.get("status"), "version": datos.get("version", 1), "updated_at": ahora(),
        }, "crear replica del evento")


# ---------------------------------------------------------------- C3 Catalogo

def migrar_c3(db, plan):
    generos = leer(db, "musicgenre")
    for doc, datos in generos:
        plan.completar("musicgenre", doc, datos, {"genre_id": datos.get("id") or doc.id})
    conocidos = {}
    for _, datos in generos:
        conocidos[str(datos["genre_id"]).lower()] = datos["genre_id"]
        conocidos[str(datos.get("description", "")).lower()] = datos["genre_id"]

    artistas = leer(db, "artists")
    for doc, datos in artistas:
        plan.completar("artists", doc, datos, {"status": "active", "version": 1})
        genero = datos.get("musicgenre")
        if genero and str(genero).lower() not in conocidos:
            plan.avisar(f"artists/{doc.id}: el genero {genero!r} no esta en musicgenre.")
    raros(plan, "artists", "status", artistas, {"active", "archived"})


# ---------------------------------------------------------------- C4 Espacios

def migrar_c4(db, plan, eventos):
    espacios = leer(db, "spaces")
    for doc, datos in espacios:
        plan.completar("spaces", doc, datos, {"capacity": None, "rented_by": "", "status": "free", "version": 1})
    raros(plan, "spaces", "status", espacios, ESTADOS_ESPACIO)
    raros(plan, "spaces", "space_type", espacios, TIPOS_ESPACIO)

    # RN-C4-05: rentals es la fuente de verdad y spaces.status su proyeccion.
    con_solicitud = {datos.get("space_id") for _, datos in leer(db, "rentals")}
    for doc, datos in espacios:
        estado = datos.get("status")
        if estado not in ("requested", "rented") or doc.id in con_solicitud:
            continue
        if not datos.get("rented_by"):
            plan.avisar(f"spaces/{doc.id}: esta {estado} pero no tiene rented_by; no se crea su solicitud.")
            continue
        rental_id = f"rental_{uuid.uuid4().hex[:12]}"
        aprobado = estado == "rented"
        plan.crear("rentals", db.collection("rentals").document(rental_id), {
            "rental_id": rental_id, "space_id": doc.id, "provider_id": datos["rented_by"],
            "status": "approved" if aprobado else "pending", "requested_at": ahora(),
            "provider_comment": None, "resolved_at": ahora() if aprobado else None,
            "comment": None, "resolved_by": None, "version": 1,
        }, f"crear solicitud {'approved' if aprobado else 'pending'} de un espacio {estado}")

    replica_eventos(db, plan, "event_refs_c4", eventos)


# ---------------------------------------------------------------- C5 Entradas

def repartir(total, partes):
    """Reparte total en `partes` enteros lo mas iguales posible (los primeros reciben el resto)."""
    return [total // partes + (1 if i < total % partes else 0) for i in range(partes)]


def migrar_c5(db, plan, eventos, cupo):
    fechas = {doc.id: datos.get("date") for doc, datos in eventos}
    entradas = leer(db, "tickets")
    for doc, datos in entradas:
        plan.completar("tickets", doc, datos, {"ticket_id": doc.id, "status": "active",
                                               "event_date": fechas.get(datos.get("event_id")), "version": 1})
    raros(plan, "tickets", "status", entradas, ESTADOS_ENTRADA)

    for doc, datos in leer(db, "passes"):
        if "quota" in datos:
            continue
        # Las entradas activas o pendientes de cancelar ocupan plaza (RN-C5-04).
        vendidas = [(d, t) for d, t in entradas if t.get("pass_id") == doc.id and t.get("status") != "cancelled"]
        quota = max(cupo, len(vendidas))
        plan.completar("passes", doc, datos, {"pass_id": doc.id, "quota": quota, "version": 1})
        # Cada entrada sin fragmento se asigna por turnos, para que el sold de cada fragmento cuadre.
        sold = [0] * FRAGMENTOS
        for i, (ticket, t) in enumerate(vendidas):
            shard = t.get("shard_id")
            if shard is None or not str(shard).isdigit() or int(shard) >= FRAGMENTOS:
                shard = str(i % FRAGMENTOS)
                plan.escrituras.append((ticket.reference, {"shard_id": shard}, False))
                plan.anotar("tickets", "asignar shard_id")
            sold[int(shard)] += 1
        for n, sub_cupo in enumerate(repartir(quota, FRAGMENTOS)):
            plan.crear("passes/*/shards", doc.reference.collection("shards").document(str(n)),
                       {"quota": max(sub_cupo, sold[n]), "sold": sold[n]}, "crear fragmento del cupo")

    replica_eventos(db, plan, "event_refs_c5", eventos)


# ---------------------------------------------------------------- C6 Merchandising

def migrar_c6(db, plan):
    productos = leer(db, "merch")
    for doc, datos in productos:
        plan.completar("merch", doc, datos, {"merch_id": doc.id, "version": 1})
    raros(plan, "merch", "category", productos, CATEGORIAS_MERCH)
    for doc, datos in leer(db, "merch_orders"):
        total = round(float(datos.get("price") or 0) * int(datos.get("quantity") or 1), 2)
        plan.completar("merch_orders", doc, datos, {"order_id": doc.id, "total": total, "version": 1})


# ---------------------------------------------------------------- Programa

def planificar(db, cupo):
    plan = Plan()
    migrar_c1(db, plan)
    eventos = migrar_c2(db, plan)
    migrar_c3(db, plan)
    migrar_c4(db, plan, eventos)
    migrar_c5(db, plan, eventos, cupo)
    migrar_c6(db, plan)
    for nombre in NO_SE_USAN:
        if next(iter(db.collection(nombre).limit(1).stream()), None) is not None:
            plan.avisar(f"La coleccion {nombre} no la usa nadie (ni PI ni los microservicios). "
                        "No se toca; podeis borrarla desde la consola si quereis.")
    return plan


def aplicar(db, plan):
    """Escribe en lotes de 400 (Firestore admite 500 operaciones por lote)."""
    for inicio in range(0, len(plan.escrituras), 400):
        lote = db.batch()
        for referencia, datos, crear in plan.escrituras[inicio:inicio + 400]:
            if crear:
                lote.create(referencia, datos)    # falla si alguien lo creo entre medias: no pisa nada
            else:
                lote.set(referencia, datos, merge=True)
        lote.commit()


def informe(plan, aplicado):
    if not plan.escrituras:
        print("La base de datos ya esta preparada: no hay nada que cambiar.")
    else:
        print("Cambios " + ("aplicados:" if aplicado else "que se aplicarian (SIMULACION, no se ha escrito nada):"))
        for coleccion in sorted(plan.resumen):
            for descripcion, veces in sorted(plan.resumen[coleccion].items()):
                print(f"  {coleccion:<16} {descripcion}: {veces} documento{'s' if veces != 1 else ''}")
        if not aplicado:
            print("\nPara escribirlos: python servicios/migrar_firebase.py --aplicar")
    if plan.avisos:
        print("\nAvisos (no se cambian solos):")
        for aviso in plan.avisos:
            print("  - " + aviso)


def main():
    argumentos = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    argumentos.add_argument("--aplicar", action="store_true", help="escribe los cambios (sin esto solo simula)")
    argumentos.add_argument("--cupo", type=int, default=500, help="cupo de los abonos que no lo tienen (500)")
    opciones = argumentos.parse_args()
    if opciones.cupo < 1:
        sys.exit("El cupo tiene que ser al menos 1.")
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        sys.exit("Falta firebase-admin: pip install -r servicios/requirements.txt")
    if not os.path.exists(CREDENCIALES):
        sys.exit(f"No encuentro la clave de servicio en {os.path.normpath(CREDENCIALES)}")
    with open(CREDENCIALES, encoding="utf-8-sig") as f:
        proyecto = json.load(f).get("project_id", "?")
    firebase_admin.initialize_app(credentials.Certificate(CREDENCIALES))
    db = firestore.client()
    print(f"Proyecto Firebase: {proyecto}\n")
    plan = planificar(db, opciones.cupo)
    if opciones.aplicar and plan.escrituras:
        aplicar(db, plan)
    informe(plan, opciones.aplicar)


if __name__ == "__main__":
    main()
