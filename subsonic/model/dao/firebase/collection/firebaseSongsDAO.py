from ....dao.interfaceSongDAO import InterfaceSongDAO
from ....dto.songDTO import SongDTO, SongsDTO


class FirebaseSongDAO(InterfaceSongDAO):

    def __init__(self, collection):
        self.collection = collection

    def _doc_to_dto(self, doc):
        d = doc.to_dict()
        s = SongDTO()
        s.id = doc.id
        s.title = d.get("title", "")
        s.author = d.get("author", "")
        s.album = d.get("album", "")
        s.musicgenre = d.get("musicgenre", "")
        s.duration = d.get("duration", 0)
        s.price = d.get("price", 0.0)
        s.rating = d.get("rating", 0)
        s.release = d.get("release", "")
        s.artist_id = d.get("artist_id", "")
        s.preview_url = d.get("preview_url", "")
        s.created_at = d.get("created_at", "")   # fecha de creacion/registro
        return s

    def get_songs(self):
        songs = SongsDTO()
        try:
            for doc in self.collection.stream():
                songs.insertSong(self._doc_to_dto(doc).songdto_to_dict())
        except Exception as e:
            print(e)
        return songs.songlist_to_json()

    def get_songs_by_artist(self, artist_id):
        songs = SongsDTO()
        try:
            query = self.collection.where("artist_id", "==", artist_id).stream()
            for doc in query:
                songs.insertSong(self._doc_to_dto(doc).songdto_to_dict())
        except Exception as e:
            print(e)
        return songs.songlist_to_json()
