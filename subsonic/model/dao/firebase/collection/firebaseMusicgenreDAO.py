from ....dao.interfaceMusicgenreDAO import InterfaceMusicgenreDAO
from ....dto.musicgenreDTO import MusicgenreDTO, MusicGenresDTO


class FirebaseMusicgenreDAO(InterfaceMusicgenreDAO):

    def __init__(self, collection):
        self.collection = collection

    def get_musicgenres(self):
        musicgenres = MusicGenresDTO()
        try:
            for doc in self.collection.stream():
                d = doc.to_dict()
                g = MusicgenreDTO()
                g.set_id(d.get("id", doc.id))
                g.set_description(d.get("description", ""))
                musicgenres.insertMusicGenre(g.musicgenre_dto_to_dictionary())
        except Exception as e:
            print(e)
        return musicgenres.musicgenreslist_to_json()
