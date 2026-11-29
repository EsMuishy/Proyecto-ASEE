"""
seed_data.py — Puebla Firestore con datos de prueba para Subsonic Festival.

Uso (con WiFi y credentials.json válido):
    py seed_data.py

Crea: géneros, artistas, canciones (con fecha), eventos, pases, espacios y merch.
Solo mete los datos en cada colección si está VACÍA (no duplica).
Para añadir más canciones: copia un bloque de la lista 'songs' y cambia
los campos (cuida que 'artist_id' coincida con un id de DEFAULT_ARTISTS).
NO crea usuarios (se crean al hacer login). Para hacer admin/provider a un
usuario, edita su campo 'role' en la colección 'users' desde la consola.
"""
import os
from firebase_admin import credentials, firestore, initialize_app

cred_path = os.path.join(os.path.dirname(__file__),
                         "model", "dao", "firebase", "credentials.json")
initialize_app(credentials.Certificate(cred_path))
db = firestore.client()


def _is_empty(collection):
    """True si la colección no tiene ningún documento."""
    try:
        return next(collection.limit(1).stream(), None) is None
    except Exception:
        return False


# ============================================================
#  ARTISTAS (8) — escritos a mano, uno por uno
# ============================================================
DEFAULT_ARTISTS = {
    "artist_nova":   {"name": "Nova Pulse",   "musicgenre": "Techno"},
    "artist_lumen":  {"name": "Lumen",        "musicgenre": "House"},
    "artist_echo":   {"name": "Echo Drift",   "musicgenre": "Trance"},
    "artist_vortex": {"name": "Vortex",       "musicgenre": "Drum & Bass"},
    "artist_mirage": {"name": "Mirage",       "musicgenre": "Progressive"},
    "artist_solace": {"name": "Solace",       "musicgenre": "Ambient"},
    "artist_pulse":  {"name": "Pulse Sync",   "musicgenre": "Electrónica"},
    "artist_wave":   {"name": "Wave Maker",   "musicgenre": "Synthwave"},
}


def seed():
    # --- Géneros ---
    genres = [
        {"id": "techno", "description": "Techno"},
        {"id": "house", "description": "House"},
        {"id": "trance", "description": "Trance"},
        {"id": "dnb", "description": "Drum & Bass"},
        {"id": "progressive", "description": "Progressive"},
        {"id": "ambient", "description": "Ambient"},
    ]
    for g in genres:
        db.collection("musicgenre").document(g["id"]).set(g)

    # --- Artistas (mete los que falten, uno por uno) ---
    existing_artists = {doc.id for doc in db.collection("artists").stream()}
    nuevos = 0
    for aid, a in DEFAULT_ARTISTS.items():
        if aid not in existing_artists:
            db.collection("artists").document(aid).set({
                "name": a["name"],
                "musicgenre": a["musicgenre"],
                "image": f"https://picsum.photos/seed/{aid}/600/400",
                "description": f"{a['name']} — {a['musicgenre']} en Subsonic.",
                "spotify_id": "",
            })
            nuevos += 1
    if nuevos:
        print(f"{nuevos} artistas cargados.")

    # ============================================================
    #  CANCIONES — escritas a mano, una por una.
    #  Cada canción dice a qué artista pertenece con "artist_id".
    #  Para AÑADIR una: copia un bloque y cambia los campos.
    #  "created_at" = fecha de registro (para "canciones recientes").
    # ============================================================
    sample_audio = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-{}.mp3"
    songs = [
        # --- Nova Pulse (3 canciones) ---
        {"title": "Aurora Shift", "author": "Nova Pulse", "album": "Single",
         "musicgenre": "Techno", "duration": "3:45", "price": 1.29, "rating": 5,
         "release": "2026", "artist_id": "artist_nova",
         "preview_url": sample_audio.format(1), "created_at": "2026-06-22"},
        {"title": "Crystal Echo", "author": "Nova Pulse", "album": "Single",
         "musicgenre": "Techno", "duration": "4:10", "price": 1.29, "rating": 4,
         "release": "2026", "artist_id": "artist_nova",
         "preview_url": sample_audio.format(2), "created_at": "2026-06-21"},
        {"title": "Deep Field", "author": "Nova Pulse", "album": "Single",
         "musicgenre": "Techno", "duration": "5:02", "price": 1.39, "rating": 5,
         "release": "2026", "artist_id": "artist_nova",
         "preview_url": sample_audio.format(3), "created_at": "2026-06-20"},

        # --- Lumen (3 canciones) ---
        {"title": "Daybreak", "author": "Lumen", "album": "Sunrise EP",
         "musicgenre": "House", "duration": "4:03", "price": 1.29, "rating": 5,
         "release": "2026", "artist_id": "artist_lumen",
         "preview_url": sample_audio.format(4), "created_at": "2026-06-19"},
        {"title": "Night Driver", "author": "Lumen", "album": "Single",
         "musicgenre": "House", "duration": "4:59", "price": 1.29, "rating": 4,
         "release": "2026", "artist_id": "artist_lumen",
         "preview_url": sample_audio.format(5), "created_at": "2026-06-18"},
        {"title": "Afterglow", "author": "Lumen", "album": "Single",
         "musicgenre": "House", "duration": "3:58", "price": 1.29, "rating": 5,
         "release": "2026", "artist_id": "artist_lumen",
         "preview_url": sample_audio.format(6), "created_at": "2026-06-17"},

        # --- Echo Drift (2 canciones) ---
        {"title": "Skyline", "author": "Echo Drift", "album": "Horizon",
         "musicgenre": "Trance", "duration": "6:40", "price": 1.49, "rating": 4,
         "release": "2026", "artist_id": "artist_echo",
         "preview_url": sample_audio.format(7), "created_at": "2026-06-16"},
        {"title": "Hyperdrive", "author": "Echo Drift", "album": "Single",
         "musicgenre": "Trance", "duration": "7:10", "price": 1.49, "rating": 5,
         "release": "2026", "artist_id": "artist_echo",
         "preview_url": sample_audio.format(8), "created_at": "2026-06-15"},

        # --- Vortex (2 canciones) ---
        {"title": "Binary Rain", "author": "Vortex", "album": "Single",
         "musicgenre": "Drum & Bass", "duration": "4:12", "price": 1.29, "rating": 4,
         "release": "2026", "artist_id": "artist_vortex",
         "preview_url": sample_audio.format(9), "created_at": "2026-06-14"},
        {"title": "Neon Ritual", "author": "Vortex", "album": "Single",
         "musicgenre": "Drum & Bass", "duration": "5:11", "price": 1.49, "rating": 5,
         "release": "2026", "artist_id": "artist_vortex",
         "preview_url": sample_audio.format(1), "created_at": "2026-06-13"},

        # --- Mirage (2 canciones) ---
        {"title": "Solar Drift", "author": "Mirage", "album": "Single",
         "musicgenre": "Progressive", "duration": "5:30", "price": 1.39, "rating": 5,
         "release": "2026", "artist_id": "artist_mirage",
         "preview_url": sample_audio.format(2), "created_at": "2026-06-12"},
        {"title": "Pulse Theory", "author": "Mirage", "album": "Single",
         "musicgenre": "Progressive", "duration": "4:44", "price": 1.29, "rating": 4,
         "release": "2026", "artist_id": "artist_mirage",
         "preview_url": sample_audio.format(3), "created_at": "2026-06-11"},

        # --- Solace (1 cancion) ---
        {"title": "Moon Circuit", "author": "Solace", "album": "Single",
         "musicgenre": "Ambient", "duration": "6:05", "price": 1.49, "rating": 4,
         "release": "2026", "artist_id": "artist_solace",
         "preview_url": sample_audio.format(4), "created_at": "2026-06-10"},

        # --- Pulse Sync (1 cancion) ---
        {"title": "Voltage Bloom", "author": "Pulse Sync", "album": "Single",
         "musicgenre": "Electrónica", "duration": "4:20", "price": 1.29, "rating": 4,
         "release": "2026", "artist_id": "artist_pulse",
         "preview_url": sample_audio.format(5), "created_at": "2026-06-09"},

        # --- Wave Maker (1 cancion) ---
        {"title": "Final Wave", "author": "Wave Maker", "album": "Single",
         "musicgenre": "Synthwave", "duration": "5:18", "price": 1.39, "rating": 5,
         "release": "2026", "artist_id": "artist_wave",
         "preview_url": sample_audio.format(6), "created_at": "2026-06-08"},
    ]
    if _is_empty(db.collection("songs")):
        for i, s in enumerate(songs, start=1):
            db.collection("songs").document(f"song_{i:02d}").set(s)
        print(f"{len(songs)} canciones cargadas.")

    # --- Eventos (4) ---
    events = {
        "event_belgium": {
            "name": "Subsonic Belgium", "date": "2026-07-24",
            "image": "https://picsum.photos/seed/belgium/800/500",
            "description": "La edición principal en Boom, Bélgica.",
            "location": "Boom, Bélgica", "price": 0,
            "artists": ["artist_nova", "artist_lumen", "artist_echo", "artist_pulse"],
            "services": ["Food trucks", "Merchandising", "Zona VIP"]},
        "event_brasil": {
            "name": "Subsonic Brasil", "date": "2027-04-30",
            "image": "https://picsum.photos/seed/brasil/800/500",
            "description": "Subsonic cruza el Atlántico hasta São Paulo.",
            "location": "Itu, São Paulo, Brasil", "price": 0,
            "artists": ["artist_lumen", "artist_echo", "artist_vortex", "artist_wave"],
            "services": ["Food trucks", "Camping"]},
        "event_spain": {
            "name": "Subsonic España", "date": "2026-09-12",
            "image": "https://picsum.photos/seed/spain/800/500",
            "description": "Edición ibérica a orillas del Mediterráneo.",
            "location": "Valencia, España", "price": 0,
            "artists": ["artist_nova", "artist_mirage", "artist_solace", "artist_pulse"],
            "services": ["Food trucks", "Merchandising", "Camping", "Zona VIP"]},
        "event_japan": {
            "name": "Subsonic Japan", "date": "2027-06-05",
            "image": "https://picsum.photos/seed/japan/800/500",
            "description": "Primera edición asiática en Tokio.",
            "location": "Tokio, Japón", "price": 0,
            "artists": ["artist_vortex", "artist_mirage", "artist_solace", "artist_wave"],
            "services": ["Food trucks", "Zona VIP"]},
    }
    if _is_empty(db.collection("events")):
        for eid, e in events.items():
            db.collection("events").document(eid).set(e)
        print(f"{len(events)} eventos cargados.")

    # --- Pases (8, varios por evento) ---
    passes = [
        {"event_id": "event_belgium", "name": "Full Madness", "price": 299.0,
         "services": ["Acceso 3 días", "Camping"],
         "description": "Acceso completo al festival."},
        {"event_id": "event_belgium", "name": "VIP Comfort", "price": 599.0,
         "services": ["Acceso 3 días", "Zona VIP", "Barra premium"],
         "description": "La mejor experiencia con accesos exclusivos."},
        {"event_id": "event_belgium", "name": "Day Pass", "price": 99.0,
         "services": ["Acceso 1 día"], "description": "Entrada para una jornada."},
        {"event_id": "event_brasil", "name": "Full Pass Brasil", "price": 280.0,
         "services": ["Acceso 3 días", "Camping"],
         "description": "Acceso completo a la edición de Brasil."},
        {"event_id": "event_brasil", "name": "Day Pass Brasil", "price": 120.0,
         "services": ["Acceso 1 día"], "description": "Entrada para una jornada."},
        {"event_id": "event_spain", "name": "Full Pass España", "price": 250.0,
         "services": ["Acceso 3 días", "Camping", "Zona de playa"],
         "description": "Acceso completo a la edición de Valencia."},
        {"event_id": "event_spain", "name": "VIP España", "price": 520.0,
         "services": ["Acceso 3 días", "Zona VIP", "Barra premium"],
         "description": "Experiencia VIP en la edición ibérica."},
        {"event_id": "event_japan", "name": "Full Pass Japan", "price": 350.0,
         "services": ["Acceso 2 días", "Welcome pack"],
         "description": "Acceso completo a la primera edición en Tokio."},
    ]
    if _is_empty(db.collection("passes")):
        for p in passes:
            db.collection("passes").add(p)
        print(f"{len(passes)} pases cargados.")

    # --- Espacios (8, varios por evento y tipo) ---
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
        {"space_type": "food truck", "event_id": "event_brasil",
         "event_name": "Subsonic Brasil", "location": "Zona Sur",
         "dimensions": "6x3 m", "size": 18, "price": 780.0, "status": "free",
         "included_services": ["Electricidad", "Agua"], "rented_by": ""},
        {"space_type": "entretenimiento", "event_id": "event_spain",
         "event_name": "Subsonic España", "location": "Playa central",
         "dimensions": "8x8 m", "size": 64, "price": 1500.0, "status": "free",
         "included_services": ["Electricidad", "Escenario pequeño"], "rented_by": ""},
        {"space_type": "merchandising", "event_id": "event_spain",
         "event_name": "Subsonic España", "location": "Paseo marítimo",
         "dimensions": "4x4 m", "size": 16, "price": 1100.0, "status": "free",
         "included_services": ["Electricidad", "Mostrador"], "rented_by": ""},
        {"space_type": "comida", "event_id": "event_japan",
         "event_name": "Subsonic Japan", "location": "Zona Este",
         "dimensions": "5x4 m", "size": 20, "price": 1000.0, "status": "free",
         "included_services": ["Electricidad", "Agua", "Frío"], "rented_by": ""},
        {"space_type": "bebida", "event_id": "event_japan",
         "event_name": "Subsonic Japan", "location": "Zona Oeste",
         "dimensions": "5x5 m", "size": 25, "price": 980.0, "status": "free",
         "included_services": ["Electricidad", "Agua"], "rented_by": ""},
    ]
    if _is_empty(db.collection("spaces")):
        for sp in spaces:
            db.collection("spaces").add(sp)
        print(f"{len(spaces)} espacios cargados.")

    # --- Merchandising (8) ---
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
        db.collection("merch").document(mid).set(m)
    print(f"{len(merch)} artículos de merchandising cargados.")

    print("Datos de prueba cargados correctamente.")


if __name__ == "__main__":
    seed()
