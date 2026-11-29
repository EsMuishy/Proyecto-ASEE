"""
Acceso a datos de C8 (patrones DAO + Abstract Factory, como en C1).

C8 no es propietario de datos de negocio: solo guarda las sesiones web y las revocaciones de rol
(servicios/MODELO_DATOS.md). La logica (impl/) solo conoce las interfaces y pide los DAO a la
factoria que devuelve get_factory():

  user_sessions/{session_id}   user_id, role, created_at, expires_at (1 hora); se borran todas las del
                               usuario cuando cambia su rol (EV-02). expires_at es un Timestamp: se puede
                               configurar una politica TTL de Firestore sobre ese campo.
  role_revocations/{user_id}   occurred_at y version del ultimo cambio de rol; caduca en 1 hora
                               (la vida maxima de un ID token de Firebase), RN-C8-05 y ADR-17.

Ademas, el DAO de autenticacion verifica en local los ID token de Firebase de la API JSON (ADR-15).
"""
