"""Logica de negocio de las recomendaciones de C7 (tag Recomendaciones de c7-analitica.yaml)."""
from datetime import date, datetime, timezone

from ..apis.recomendaciones_api_base import BaseRecomendacionesApi
from ..dao.factory import get_factory
from ..models.artist_recommendation import ArtistRecommendation
from ..models.personal_recommendations import PersonalRecommendations
from ..models.personal_recommendations_events_inner import PersonalRecommendationsEventsInner
from ..models.personal_recommendations_slots_inner import PersonalRecommendationsSlotsInner
from .clientes import get_clientes
from .comun import ErrorApi, requerir_rol


def ahora():
    return datetime.now(timezone.utc)


def _fecha_hora(texto):
    fecha = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=timezone.utc)


def _artistas_del_evento(doc):
    """Artistas del cartel (sin repetir y sin cancelados) segun la copia de la escaleta (EV-04 y EV-05)."""
    slots = sorted((s for s in doc["slots"].values() if s["status"] != "cancelled"), key=lambda s: s["start"])
    return list(dict.fromkeys(s["artist_id"] for s in slots))


class Recomendaciones(BaseRecomendacionesApi):

    async def recommend_artists(self, artist_id, limit):
        """RN-C7-04: primero los del mismo genero y, si faltan, los que comparten evento (I-12).
        Sin C3 -> 503. Sin C2 solo se pierden los de evento compartido (degradacion parcial)."""
        limite = limit or 4
        clientes = get_clientes()
        artista = clientes.artista(artist_id)
        if artista is None:
            raise ErrorApi.no_encontrado("No existe el artista.")
        del_genero = [a for a in clientes.artistas(genre=artista["musicgenre"]) if a["artist_id"] != artist_id]

        compartidos = []
        try:
            eventos = sorted({s["event_id"] for s in clientes.actuaciones(artist_id)})
        except ErrorApi:
            eventos = []                                   # C2 no responde: solo por genero
        replica = get_factory().getStatsDAO()
        for event_id in eventos:
            doc = replica.get_event_sales(event_id)
            compartidos += [a for a in (_artistas_del_evento(doc) if doc else []) if a != artist_id]
        compartidos = list(dict.fromkeys(compartidos))

        mismo_genero = {a["artist_id"] for a in del_genero}
        faltan = [a for a in compartidos if a not in mismo_genero]
        de_evento = clientes.artistas(ids=faltan) if faltan else []          # una sola llamada a C3

        resultado = [(a, "same_genre", 1.0 if a["artist_id"] in compartidos else 0.8) for a in del_genero]
        resultado.sort(key=lambda r: (-r[2], r[0]["name"].lower()))
        resultado += sorted(((a, "shared_event", 0.5) for a in de_evento), key=lambda r: r[0]["name"].lower())
        return [ArtistRecommendation(artist_id=a["artist_id"], name=a["name"], musicgenre=a["musicgenre"],
                                     image=a.get("image"), reason=motivo, score=puntos)
                for a, motivo, puntos in resultado[:limite]]

    async def recommend_for_me(self, limit):
        """RN-C7-05: con consentimiento, por afinidad de genero (user_affinity); sin el, o sin compras que
        den afinidad, recomendaciones genericas (eventos mas vendidos). Solo usa las vistas de C7: las
        copias de la escaleta no traen el nombre del artista, asi que `name` es el artist_id."""
        ctx = requerir_rol("client")
        limite = limit or 5
        dao = get_factory().getStatsDAO()
        pesos = (get_factory().getAffinityDAO().get_affinity(ctx.user_id) or {}).get("genres") or {}
        maximo = max(pesos.values(), default=0)
        artistas = {i: a for i, a in dao.get_all_artist_stats().items() if a["status"] == "active"}
        hoy, ahora_ = date.today().isoformat(), ahora()
        proximos = {i: d for i, d in dao.get_all_event_sales().items()
                    if d["status"] == "published" and d["date"] and d["date"] >= hoy}

        if maximo > 0:
            def peso(artist_id):
                return pesos.get(artistas.get(artist_id, {}).get("musicgenre"), 0) / maximo
            pesos_evento = {}
            for i, d in proximos.items():
                cartel = _artistas_del_evento(d)
                pesos_evento[i] = sum(peso(a) for a in cartel) / len(cartel) if cartel else 0.0
            eventos = sorted(((i, p) for i, p in pesos_evento.items() if p > 0), key=lambda e: (-e[1], proximos[e[0]]["date"]))
            ranking_artistas = sorted(((a, peso(a)) for a in artistas if peso(a) > 0), key=lambda a: (-a[1], a[0]))
            motivo, peso_slot = "affinity", peso
        else:
            vendidas = max((d["tickets_sold"] for d in proximos.values()), default=0)
            eventos = sorted((((i, (d["tickets_sold"] + 1) / (vendidas + 1)) for i, d in proximos.items())),
                             key=lambda e: (-e[1], proximos[e[0]]["date"]))
            puntos_artista = {}
            for i, p in eventos:
                for a in _artistas_del_evento(proximos[i]):
                    puntos_artista.setdefault(a, p)
            ranking_artistas = list(puntos_artista.items())
            pop = dict(eventos)
            motivo = "shared_event"
            peso_slot = None

        eventos = eventos[:limite]
        slots = []
        for i, d in proximos.items():
            if peso_slot is None and i not in dict(eventos):
                continue
            for slot_id, s in d["slots"].items():
                inicio = _fecha_hora(s["start"])
                p = peso_slot(s["artist_id"]) if peso_slot else pop[i]
                if s["status"] != "cancelled" and inicio >= ahora_ and p > 0:
                    slots.append((inicio, slot_id, i, s, p))
        slots.sort(key=lambda s: (-s[4], s[0]) if peso_slot else (s[0], s[1]))

        return PersonalRecommendations(
            artists=[ArtistRecommendation(artist_id=a, name=a, musicgenre=artistas.get(a, {}).get("musicgenre"),
                                          reason=motivo, score=round(p, 2)) for a, p in ranking_artistas[:limite]],
            events=[PersonalRecommendationsEventsInner(event_id=i, name=proximos[i]["name"] or i,
                                                       date=date.fromisoformat(proximos[i]["date"]), score=round(p, 2))
                    for i, p in eventos],
            slots=[PersonalRecommendationsSlotsInner(slot_id=slot_id, event_id=i, artist_id=s["artist_id"],
                                                     artist_name=s["artist_id"], start=inicio, score=round(p, 2))
                   for inicio, slot_id, i, s, p in slots[:limite]])
