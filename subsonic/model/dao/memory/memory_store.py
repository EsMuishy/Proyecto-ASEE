"""
Almacén de datos de prueba en memoria para la versión DEMO (sin Firebase).
Simula las colecciones de Firestore con listas/diccionarios de Python.
"""

GENRES = [
    {"id": "techno", "description": "Techno"},
    {"id": "house", "description": "House"},
    {"id": "trance", "description": "Trance"},
    {"id": "dnb", "description": "Drum & Bass"},
]

ARTISTS = {
    "artist_nova": {
        "id": "artist_nova", "name": "Nova Pulse", "musicgenre": "Techno",
        "image": "https://picsum.photos/seed/nova/600/400",
        "description": "Directo techno hipnótico desde Berlín.", "spotify_id": "",
    },
    "artist_lumen": {
        "id": "artist_lumen", "name": "Lumen", "musicgenre": "House",
        "image": "https://picsum.photos/seed/lumen/600/400",
        "description": "House luminoso y melódico.", "spotify_id": "",
    },
    "artist_echo": {
        "id": "artist_echo", "name": "Echo Drift", "musicgenre": "Trance",
        "image": "https://picsum.photos/seed/echo/600/400",
        "description": "Trance épico para grandes escenarios.", "spotify_id": "",
    },
    "artist_vortex": {
        "id": "artist_vortex", "name": "Vortex", "musicgenre": "Drum & Bass",
        "image": "https://picsum.photos/seed/vortex/600/400",
        "description": "Drum & bass potente y rompedor.", "spotify_id": "",
    },
    "artist_mirage": {
        "id": "artist_mirage", "name": "Mirage", "musicgenre": "Progressive",
        "image": "https://picsum.photos/seed/mirage/600/400",
        "description": "Progressive house para atardeceres.", "spotify_id": "",
    },
    "artist_solace": {
        "id": "artist_solace", "name": "Solace", "musicgenre": "Ambient",
        "image": "https://picsum.photos/seed/solace/600/400",
        "description": "Ambient envolvente y cinematográfico.", "spotify_id": "",
    },
}

_AUDIO = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-{}.mp3"
SONGS = [
    {"id": "song1", "title": "Subsurface", "author": "Nova Pulse", "album": "Depths",
     "musicgenre": "Techno", "duration": "5:12", "price": 1.29, "rating": 4,
     "release": "2025", "artist_id": "artist_nova", "preview_url": _AUDIO.format(1),
     "created_at": "2026-01-15"},
    {"id": "song2", "title": "Daybreak", "author": "Lumen", "album": "Sunrise EP",
     "musicgenre": "House", "duration": "4:03", "price": 1.29, "rating": 5,
     "release": "2025", "artist_id": "artist_lumen", "preview_url": _AUDIO.format(2),
     "created_at": "2026-03-22"},
    {"id": "song3", "title": "Skyline", "author": "Echo Drift", "album": "Horizon",
     "musicgenre": "Trance", "duration": "6:40", "price": 1.49, "rating": 4,
     "release": "2024", "artist_id": "artist_echo", "preview_url": _AUDIO.format(3),
     "created_at": "2026-02-10"},
    {"id": "song4", "title": "Aurora Shift", "author": "Nova Pulse", "album": "Single",
     "musicgenre": "Techno", "duration": "3:45", "price": 1.29, "rating": 5,
     "release": "2026", "artist_id": "artist_nova", "preview_url": _AUDIO.format(4),
     "created_at": "2026-06-20"},
    {"id": "song5", "title": "Binary Rain", "author": "Vortex", "album": "Single",
     "musicgenre": "Drum & Bass", "duration": "4:12", "price": 1.29, "rating": 4,
     "release": "2026", "artist_id": "artist_vortex", "preview_url": _AUDIO.format(5),
     "created_at": "2026-06-19"},
    {"id": "song6", "title": "Afterglow", "author": "Mirage", "album": "Single",
     "musicgenre": "Progressive", "duration": "5:01", "price": 1.39, "rating": 5,
     "release": "2026", "artist_id": "artist_mirage", "preview_url": _AUDIO.format(6),
     "created_at": "2026-06-18"},
    {"id": "song7", "title": "Moon Circuit", "author": "Solace", "album": "Single",
     "musicgenre": "Ambient", "duration": "6:05", "price": 1.49, "rating": 4,
     "release": "2026", "artist_id": "artist_solace", "preview_url": _AUDIO.format(7),
     "created_at": "2026-06-17"},
    {"id": "song8", "title": "Night Driver", "author": "Lumen", "album": "Single",
     "musicgenre": "House", "duration": "4:59", "price": 1.29, "rating": 4,
     "release": "2026", "artist_id": "artist_lumen", "preview_url": _AUDIO.format(8),
     "created_at": "2026-06-16"},
    {"id": "song9", "title": "Crystal Echo", "author": "Nova Pulse", "album": "Single",
     "musicgenre": "Techno", "duration": "5:22", "price": 1.39, "rating": 5,
     "release": "2026", "artist_id": "artist_nova", "preview_url": _AUDIO.format(9),
     "created_at": "2026-06-15"},
    {"id": "song10", "title": "Neon Ritual", "author": "Vortex", "album": "Single",
     "musicgenre": "Drum & Bass", "duration": "5:11", "price": 1.49, "rating": 5,
     "release": "2026", "artist_id": "artist_vortex", "preview_url": _AUDIO.format(1),
     "created_at": "2026-06-14"},
]

EVENTS = {
    "event_belgium": {
        "id": "event_belgium", "name": "Subsonic Belgium", "date": "2026-07-24",
        "image": "https://picsum.photos/seed/belgium/800/500",
        "description": "La edición principal en Boom, Bélgica.",
        "location": "Boom, Bélgica", "price": 0,
        "artists": ["artist_nova", "artist_lumen", "artist_echo"],
        "services": ["Food trucks", "Merchandising", "Zona VIP"],
    },
    "event_brasil": {
        "id": "event_brasil", "name": "Subsonic Brasil", "date": "2027-04-30",
        "image": "https://picsum.photos/seed/brasil/800/500",
        "description": "Subsonic cruza el Atlántico hasta São Paulo.",
        "location": "Itu, São Paulo, Brasil", "price": 0,
        "artists": ["artist_lumen", "artist_echo"],
        "services": ["Food trucks", "Camping"],
    },
}

PASSES = [
    {"id": "pass1", "event_id": "event_belgium", "name": "Full Madness", "price": 299.0,
     "services": ["Acceso 3 días", "Camping"], "description": "Acceso completo al festival."},
    {"id": "pass2", "event_id": "event_belgium", "name": "VIP Comfort", "price": 599.0,
     "services": ["Acceso 3 días", "Zona VIP", "Barra premium"],
     "description": "La mejor experiencia con accesos exclusivos."},
    {"id": "pass3", "event_id": "event_brasil", "name": "Day Pass", "price": 120.0,
     "services": ["Acceso 1 día"], "description": "Entrada para una jornada."},
]

SPACES = {
    "space1": {"id": "space1", "space_type": "food truck", "event_id": "event_belgium",
               "event_name": "Subsonic Belgium", "location": "Zona Norte",
               "dimensions": "6x3 m", "size": 18, "price": 800.0, "status": "free",
               "included_services": ["Electricidad", "Agua"], "rented_by": ""},
    "space2": {"id": "space2", "space_type": "merchandising", "event_id": "event_belgium",
               "event_name": "Subsonic Belgium", "location": "Entrada principal",
               "dimensions": "4x4 m", "size": 16, "price": 1200.0, "status": "free",
               "included_services": ["Electricidad", "Mostrador"], "rented_by": ""},
    "space3": {"id": "space3", "space_type": "bebida", "event_id": "event_brasil",
               "event_name": "Subsonic Brasil", "location": "Zona central",
               "dimensions": "5x5 m", "size": 25, "price": 950.0, "status": "free",
               "included_services": ["Electricidad", "Agua", "Refrigeración"], "rented_by": ""},
}

# Entradas. Arranca con un par de compras de ejemplo para que el panel de
# estadisticas del admin no salga vacio. Lo que compres se anade aqui.
TICKETS = {
    "ticket_demo1": {
        "id": "ticket_demo1", "user_id": "demo_client", "event_id": "event_belgium",
        "pass_id": "pass1", "event_name": "Subsonic Belgium", "pass_name": "Full Madness",
        "price": 299.0, "purchase_date": "2026-09-01 18:30:00", "status": "active",
    },
    "ticket_demo2": {
        "id": "ticket_demo2", "user_id": "demo_client", "event_id": "event_brasil",
        "pass_id": "pass3", "event_name": "Subsonic Brasil", "pass_name": "Day Pass",
        "price": 120.0, "purchase_date": "2026-09-10 12:05:00", "status": "active",
    },
}

# Usuarios demo. En Firebase estan en la coleccion 'users' y el id es el UID
# de Firebase Authentication. Aqui el id coincide con el que usa /demo-login/<rol>.
USERS = {
    "demo_client": {
        "user_id": "demo_client", "email": "client@subsonic.test", "name": "Cliente Demo",
        "address": "Calle Falsa 123", "role": "client",
        "service_type": "", "service_description": "",
    },
    "demo_provider": {
        "user_id": "demo_provider", "email": "provider@subsonic.test", "name": "Proveedor Demo",
        "address": "Polígono Sur 7", "role": "provider",
        "service_type": "comida",
        "service_description": "Food truck de bocadillos y opciones vegetarianas.",
    },
    "demo_admin": {
        "user_id": "demo_admin", "email": "admin@subsonic.test", "name": "Admin Demo",
        "address": "", "role": "admin",
        "service_type": "", "service_description": "",
    },
    "prov_burger": {
        "user_id": "prov_burger", "email": "hola@burgersonica.test", "name": "Burger Sónica",
        "address": "", "role": "provider", "service_type": "comida",
        "service_description": "Hamburguesas gourmet y opciones veganas.",
    },
    "prov_vinilos": {
        "user_id": "prov_vinilos", "email": "info@vinilosdelbajo.test", "name": "Vinilos del Bajo",
        "address": "", "role": "provider", "service_type": "merchandising",
        "service_description": "Tienda de vinilos y coleccionables de música electrónica.",
    },
}

# --- Merchandising (demo) ---
MERCH = {
    "merch1": {"id": "merch1", "name": "Camiseta Subsonic 2026", "price": 25.0,
               "image": "https://picsum.photos/seed/tshirt/400/400",
               "description": "Camiseta oficial del festival, algodón orgánico.",
               "category": "ropa", "stock": 120},
    "merch2": {"id": "merch2", "name": "Vinilo Recopilatorio", "price": 32.0,
               "image": "https://picsum.photos/seed/vinyl/400/400",
               "description": "LP con los temas de los artistas del cartel.",
               "category": "vinilo", "stock": 60},
    "merch3": {"id": "merch3", "name": "Sudadera Neon", "price": 45.0,
               "image": "https://picsum.photos/seed/hoodie/400/400",
               "description": "Sudadera con estampado neón del logo Subsonic.",
               "category": "ropa", "stock": 80},
    "merch4": {"id": "merch4", "name": "Gorra Bordada", "price": 18.0,
               "image": "https://picsum.photos/seed/cap/400/400",
               "description": "Gorra negra con el logo Subsonic bordado.",
               "category": "accesorio", "stock": 150},
    "merch5": {"id": "merch5", "name": "Tote Bag Festival", "price": 12.0,
               "image": "https://picsum.photos/seed/totebag/400/400",
               "description": "Bolsa de tela resistente con el cartel del año.",
               "category": "accesorio", "stock": 200},
    "merch6": {"id": "merch6", "name": "Riñonera Rave", "price": 22.0,
               "image": "https://picsum.photos/seed/bumbag/400/400",
               "description": "Riñonera impermeable, perfecta para el festival.",
               "category": "accesorio", "stock": 90},
    "merch7": {"id": "merch7", "name": "Set de Pegatinas", "price": 6.0,
               "image": "https://picsum.photos/seed/stickers/400/400",
               "description": "Pack de 10 pegatinas holográficas Subsonic.",
               "category": "accesorio", "stock": 300},
    "merch8": {"id": "merch8", "name": "Botella Reutilizable", "price": 15.0,
               "image": "https://picsum.photos/seed/bottle/400/400",
               "description": "Botella de acero inoxidable de 750 ml.",
               "category": "accesorio", "stock": 110},
}

# Compras de merch realizadas durante la sesion (vacio al arrancar)
MERCH_ORDERS = {}
