"""
Acceso a datos de C3 (patrones DAO + Abstract Factory, como en Subsonic).

La logica de negocio (impl/) solo conoce las interfaces y pide los DAO a la
factoria que devuelve get_factory(). Los DAO devuelven los modelos generados
en models/ (Artist, Song, Genre), que hacen el papel de DTO.
"""
