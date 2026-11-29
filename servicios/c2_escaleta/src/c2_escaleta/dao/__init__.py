"""
Acceso a datos de C2 (patrones DAO + Abstract Factory, como en Subsonic).

La logica de negocio (impl/) solo conoce las interfaces y pide los DAO a la
factoria que devuelve get_factory(). Los DAO devuelven los modelos generados
en models/ (Event, Slot), que hacen el papel de DTO.
"""
