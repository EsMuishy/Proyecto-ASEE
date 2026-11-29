from ....dao.interfaceArtistDAO import InterfaceArtistDAO
from ....dto.artistDTO import ArtistDTO, ArtistsDTO


class FirebaseArtistDAO(InterfaceArtistDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        a = ArtistDTO()
        a.set_id(doc.id)
        a.set_name(d.get("name", ""))
        a.set_musicgenre(d.get("musicgenre", ""))
        a.set_image(d.get("image", ""))
        a.set_description(d.get("description", ""))
        a.set_spotify_id(d.get("spotify_id", ""))
        return a

    def get_artists(self):
        artists = ArtistsDTO()
        try:
            for doc in self.collection.stream():
                artists.insertArtist(self._doc_to_dto(doc).artistdto_to_dict())
        except Exception as e:
            print(e)
        return artists.artistlist_to_json()

    def get_artist(self, artist_id):
        a = ArtistDTO()
        try:
            doc = self.collection.document(artist_id).get()
            if doc.exists:
                a = self._doc_to_dto(doc)
        except Exception as e:
            print(e)
        import json
        return json.dumps(a.artistdto_to_dict())

    def get_artists_by_event(self, event_id):
        # Los artistas de un evento se resuelven a partir de la lista de ids
        # almacenada en el propio evento; este metodo permite filtrar por
        # un campo event_ids si el modelo lo necesitara.
        artists = ArtistsDTO()
        try:
            query = self.collection.where("event_ids", "array_contains", event_id).stream()
            for doc in query:
                artists.insertArtist(self._doc_to_dto(doc).artistdto_to_dict())
        except Exception as e:
            print(e)
        return artists.artistlist_to_json()
