"""
auto_seed.py — Carga datos de prueba en Firestore SOLO si las colecciones
estan vacias. Se ejecuta automaticamente al arrancar en modo Firebase.

Es idempotente: si ya hay datos, NO toca nada (no duplica ni borra las
entradas/compras reales de los usuarios).
"""


def _is_empty(collection):
    """True si la coleccion no tiene ningun documento."""
    try:
        return next(collection.limit(1).stream(), None) is None
    except Exception:
        return False


def seed_if_empty(connector):
    """
    Recibe el FirebaseConnector y carga los datos de prueba en cada
    coleccion que este vacia.
    """
    db = connector.get_db()
    if db is None:
        return

    # --- Eventos ---
    if _is_empty(connector.get_event_collection()):
        events = {
            "event_belgium": {
                "name": "Subsonic Belgium", "date": "2026-07-24",
                "image": "https://picsum.photos/seed/belgium/800/500",
                "description": "La edición principal en Boom, Bélgica.",
                "location": "Boom, Bélgica", "price": 0,
                "artists": ["artist_nova", "artist_lumen", "artist_echo"],
                "services": ["Food trucks", "Merchandising", "Zona VIP"],
            },
            "event_brasil": {
                "name": "Subsonic Brasil", "date": "2027-04-30",
                "image": "https://picsum.photos/seed/brasil/800/500",
                "description": "Subsonic cruza el Atlántico hasta São Paulo.",
                "location": "Itu, São Paulo, Brasil", "price": 0,
                "artists": ["artist_lumen", "artist_echo"],
                "services": ["Food trucks", "Camping"],
            },
        }
        for eid, e in events.items():
            connector.get_event_collection().document(eid).set(e)
        print("[auto-seed] eventos cargados.")

    # --- Artistas ---
    if _is_empty(connector.get_artist_collection()):
        artists = {
            "artist_nova": {"name": "Nova Pulse", "musicgenre": "Techno",
                            "image": "https://picsum.photos/seed/nova/600/400",
                            "description": "Directo techno hipnótico desde Berlín.",
                            "spotify_id": ""},
            "artist_lumen": {"name": "Lumen", "musicgenre": "House",
                             "image": "https://picsum.photos/seed/lumen/600/400",
                             "description": "House luminoso y melódico.",
                             "spotify_id": ""},
            "artist_echo": {"name": "Echo Drift", "musicgenre": "Trance",
                            "image": "https://picsum.photos/seed/echo/600/400",
                            "description": "Trance épico para grandes escenarios.",
                            "spotify_id": ""},
        }
        for aid, a in artists.items():
            connector.get_artist_collection().document(aid).set(a)
        print("[auto-seed] artistas cargados.")

    # --- Canciones ---
    if _is_empty(connector.get_songs_collection()):
        audio = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-{}.mp3"
        songs = [
            {"title": "Subsurface", "author": "Nova Pulse", "album": "Depths",
             "musicgenre": "Techno", "duration": "5:12", "price": 1.29, "rating": 4,
             "release": "2025", "artist_id": "artist_nova",
             "preview_url": audio.format(1), "created_at": "2026-01-15"},
            {"title": "Daybreak", "author": "Lumen", "album": "Sunrise EP",
             "musicgenre": "House", "duration": "4:03", "price": 1.29, "rating": 5,
             "release": "2025", "artist_id": "artist_lumen",
             "preview_url": audio.format(2), "created_at": "2026-03-22"},
            {"title": "Skyline", "author": "Echo Drift", "album": "Horizon",
             "musicgenre": "Trance", "duration": "6:40", "price": 1.49, "rating": 4,
             "release": "2024", "artist_id": "artist_echo",
             "preview_url": audio.format(3), "created_at": "2026-02-10"},
        ]
        for s in songs:
            connector.get_songs_collection().add(s)
        print("[auto-seed] canciones cargadas.")

    # --- Pases ---
    if _is_empty(connector.get_pass_collection()):
        passes = [
            {"event_id": "event_belgium", "name": "Full Madness", "price": 299.0,
             "services": ["Acceso 3 días", "Camping"],
             "description": "Acceso completo al festival."},
            {"event_id": "event_belgium", "name": "VIP Comfort", "price": 599.0,
             "services": ["Acceso 3 días", "Zona VIP", "Barra premium"],
             "description": "La mejor experiencia con accesos exclusivos."},
            {"event_id": "event_brasil", "name": "Day Pass", "price": 120.0,
             "services": ["Acceso 1 día"], "description": "Entrada para una jornada."},
        ]
        for p in passes:
            connector.get_pass_collection().add(p)
        print("[auto-seed] pases cargados.")

    # --- Espacios ---
    if _is_empty(connector.get_space_collection()):
        spaces = [
            {"space_type": "food truck", "event_id": "event_belgium",
             "event_name": "Subsonic Belgium", "location": "Zona Norte",
             "dimensions": "6x3 m", "size": 18, "price": 800.0, "status": "free",
             "included_services": ["Electricidad", "Agua"], "rented_by": ""},
            {"space_type": "merchandising", "event_id": "event_belgium",
             "event_name": "Subsonic Belgium", "location": "Entrada principal",
             "dimensions": "4x4 m", "size": 16, "price": 1200.0, "status": "free",
             "included_services": ["Electricidad", "Mostrador"], "rented_by": ""},
            {"space_type": "bebida", "event_id": "event_brasil",
             "event_name": "Subsonic Brasil", "location": "Zona central",
             "dimensions": "5x5 m", "size": 25, "price": 950.0, "status": "free",
             "included_services": ["Electricidad", "Agua", "Refrigeración"], "rented_by": ""},
        ]
        for sp in spaces:
            connector.get_space_collection().add(sp)
        print("[auto-seed] espacios cargados.")

    # --- Merchandising ---
    if _is_empty(connector.get_merch_collection()):
        merch = {
            "merch1": {"name": "Camiseta Subsonic 2026", "price": 25.0,
                       "image": "https://picsum.photos/seed/tshirt/400/400",
                       "description": "Camiseta oficial del festival, algodón orgánico.",
                       "category": "ropa", "stock": 120},
            "merch2": {"name": "Vinilo Recopilatorio", "price": 32.0,
                       "image": "https://picsum.photos/seed/vinyl/400/400",
                       "description": "LP con los temas de los artistas del cartel.",
                       "category": "vinilo", "stock": 60},
            "merch3": {"name": "Sudadera Neon", "price": 45.0,
                       "image": "https://picsum.photos/seed/hoodie/400/400",
                       "description": "Sudadera con estampado neón del logo Subsonic.",
                       "category": "ropa", "stock": 80},
            "merch4": {"name": "Gorra Bordada", "price": 18.0,
                       "image": "https://picsum.photos/seed/cap/400/400",
                       "description": "Gorra negra con el logo Subsonic bordado.",
                       "category": "accesorio", "stock": 150},
            "merch5": {"name": "Tote Bag Festival", "price": 12.0,
                       "image": "https://picsum.photos/seed/totebag/400/400",
                       "description": "Bolsa de tela resistente con el cartel del año.",
                       "category": "accesorio", "stock": 200},
            "merch6": {"name": "Riñonera Rave", "price": 22.0,
                       "image": "https://picsum.photos/seed/bumbag/400/400",
                       "description": "Riñonera impermeable, perfecta para el festival.",
                       "category": "accesorio", "stock": 90},
            "merch7": {"name": "Set de Pegatinas", "price": 6.0,
                       "image": "https://picsum.photos/seed/stickers/400/400",
                       "description": "Pack de 10 pegatinas holográficas Subsonic.",
                       "category": "accesorio", "stock": 300},
            "merch8": {"name": "Botella Reutilizable", "price": 15.0,
                       "image": "https://picsum.photos/seed/bottle/400/400",
                       "description": "Botella de acero inoxidable de 750 ml.",
                       "category": "accesorio", "stock": 110},
        }
        for mid, m in merch.items():
            connector.get_merch_collection().document(mid).set(m)
        print("[auto-seed] merchandising cargado.")
