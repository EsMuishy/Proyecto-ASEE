import json


class ArtistsDTO:
    def __init__(self):
        self.artistlist = []

    def insertArtist(self, elem):
        self.artistlist.append(elem)

    def artistlist_to_json(self):
        return json.dumps(self.artistlist)


class ArtistDTO:
    def __init__(self):
        self.id = None
        self.name = None
        self.musicgenre = None
        self.image = None
        self.description = None
        self.spotify_id = None

    def is_Empty(self):
        return self.id is None and self.name is None

    def get_id(self):
        return self.id

    def set_id(self, id):
        self.id = id

    def get_name(self):
        return self.name

    def set_name(self, name):
        self.name = name

    def get_musicgenre(self):
        return self.musicgenre

    def set_musicgenre(self, musicgenre):
        self.musicgenre = musicgenre

    def get_image(self):
        return self.image

    def set_image(self, image):
        self.image = image

    def get_description(self):
        return self.description

    def set_description(self, description):
        self.description = description

    def get_spotify_id(self):
        return self.spotify_id

    def set_spotify_id(self, spotify_id):
        self.spotify_id = spotify_id

    def artistdto_to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "musicgenre": self.musicgenre,
            "image": self.image,
            "description": self.description,
            "spotify_id": self.spotify_id,
        }
