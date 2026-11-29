"""
Comprueba que los DAO de Firebase de cada microservicio entienden los datos REALES de Firestore.

SOLO LEE: no escribe nada en la base de datos. Usa la misma clave de servicio que PI
(subsonic/model/dao/firebase/credentials.json).

    python servicios\\comprobar_firebase.py            (todos los que tienen DAO de Firebase)
    python servicios\\comprobar_firebase.py c5 c6      (solo esos)

Para cada microservicio lee sus colecciones con sus DAO de Firebase, igual que lo haria la API,
y dice cuantos documentos ha podido convertir a los modelos del YAML. Si alguno falla, muestra
el documento y el error para poder arreglarlo (en el DAO o en la consola de Firebase).
"""
import importlib
import os
import sys
import traceback

RAIZ = os.path.dirname(os.path.abspath(__file__))


def _c1(f):
    usuarios = f.getUserDAO().get_users()
    metodos = sum(len(f.getPaymentMethodDAO().get_payment_methods(u.user_id)) for u in usuarios)
    return {"users": len(usuarios), "payment_methods": metodos, "outbox_c1": len(f.getOutboxDAO().get_events())}


def _c2(f):
    eventos = f.getEventDAO().get_events()
    slots = f.getSlotDAO().get_slots()
    huerfanos = [s.slot_id for s in slots if s.event_id not in {e.event_id for e in eventos}]
    resultado = {"events": len(eventos), "slots": len(slots), "outbox_c2": len(f.getOutboxDAO().get_events())}
    if huerfanos:
        resultado["AVISO slots sin evento"] = huerfanos
    return resultado


def _c3(f):
    artistas = f.getArtistDAO().get_artists()
    generos = {g.genre_id for g in f.getGenreDAO().get_genres()}
    canciones = f.getSongDAO().get_songs()
    resultado = {"artists": len(artistas), "songs": len(canciones), "musicgenre": len(generos),
                 "outbox_c3": len(f.getOutboxDAO().get_events())}
    desconocidos = sorted({x.musicgenre for x in artistas + canciones if x.musicgenre and x.musicgenre not in generos})
    if desconocidos:
        resultado["AVISO generos que no estan en musicgenre"] = desconocidos
    return resultado


def _c4(f):
    espacios = f.getSpaceDAO().get_spaces()
    alquileres = f.getRentalDAO().get_rentals()
    huerfanos = [r.rental_id for r in alquileres if r.space_id not in {s.space_id for s in espacios}]
    resultado = {"spaces": len(espacios), "rentals": len(alquileres),
                 "event_refs_c4": len(f.getEventRefDAO().get_events()), "outbox_c4": len(f.getOutboxDAO().get_events())}
    if huerfanos:
        resultado["AVISO rentals sin espacio"] = huerfanos
    return resultado


def _c5(f):
    abonos = f.getPassDAO().get_passes()
    sin_fragmentos = [p.pass_id for p in abonos if not f.getPassDAO().get_shards(p.pass_id)]
    resultado = {"passes": len(abonos), "plazas libres": sum(p.available for p in abonos),
                 "tickets": len(f.getTicketDAO().get_tickets()),
                 "event_refs_c5": len(f.getEventRefDAO().get_events()), "outbox_c5": len(f.getOutboxDAO().get_events())}
    if sin_fragmentos:
        resultado["AVISO abonos sin fragmentos"] = sin_fragmentos
    return resultado


def _c6(f):
    return {"merch": len(f.getMerchDAO().get_all_merch()), "merch_orders": len(f.getOrderDAO().get_orders()),
            "outbox_c6": len(f.getOutboxDAO().get_events())}


def _c7(f):
    stats = f.getStatsDAO()
    return {"stats_event_sales": len(stats.get_all_event_sales()), "stats_spaces": len(stats.get_all_space_stats()),
            "stats_merch": len(stats.get_all_merch_stats()), "usuarios por rol": stats.get_user_roles(),
            "stats_artists": len(stats.get_all_artist_stats())}


def _c8(f):
    # Las sesiones y revocaciones se crean al iniciar sesion: no hay nada que listar, asi que solo se
    # comprueba que las dos colecciones se pueden consultar (sin escribir nada).
    f.getSessionDAO().get_session("comprobacion")
    f.getRevocationDAO().get_revocation("comprobacion")
    return {"user_sessions": "se puede consultar", "role_revocations": "se puede consultar",
            "login con Firebase": f.getAuthDAO().firebase_disponible()}


COMPROBACIONES = {"c1": ("c1_usuarios", _c1), "c2": ("c2_escaleta", _c2), "c3": ("c3_catalogo", _c3), "c4": ("c4_espacios", _c4),
                  "c5": ("c5_entradas", _c5), "c6": ("c6_merchandising", _c6), "c7": ("c7_analitica", _c7),
                  "c8": ("c8_gateway", _c8)}


def comprobar(codigo):
    paquete, funcion = COMPROBACIONES[codigo]
    sys.path.insert(0, os.path.join(RAIZ, paquete, "src"))
    factoria = importlib.import_module(f"{paquete}.dao.firebase.firebaseDAOFactory").FirebaseDAOFactory()
    return funcion(factoria)


def main():
    codigos = [c.lower()[:2] for c in sys.argv[1:]] or list(COMPROBACIONES)
    desconocidos = [c for c in codigos if c not in COMPROBACIONES]
    if desconocidos:
        sys.exit(f"Sin DAO de Firebase todavia: {', '.join(desconocidos)}. Disponibles: {', '.join(COMPROBACIONES)}")
    fallos = 0
    for codigo in codigos:
        print(f"== {codigo.upper()} · {COMPROBACIONES[codigo][0]}")
        try:
            for nombre, valor in comprobar(codigo).items():
                print(f"   {nombre}: {valor}")
        except Exception as error:          # noqa: BLE001 - se quiere ver cualquier fallo
            fallos += 1
            print(f"   ERROR: {type(error).__name__}: {error}")
            traceback.print_exc(limit=-3)
    print("\nTodo se lee bien." if not fallos else f"\n{fallos} microservicio(s) con errores.")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
