import time
from collections import defaultdict, deque
from functools import wraps
from threading import Lock

from flask import current_app, g, request, session

from app.db import query_one
from app.errores import ApiError


def cargar_admin() -> dict:
    """Verifica la sesión y deja el admin en g.admin. Lanza 401 si no hay sesión válida."""
    id_usuario = session.get('id_usuario')
    if not id_usuario:
        raise ApiError(401, 'Debes iniciar sesión.')
    admin = query_one(
        'SELECT id_usuario, nombre, correo FROM usuarios WHERE id_usuario = %s AND activo = 1',
        (id_usuario,),
    )
    if not admin:
        session.clear()
        raise ApiError(401, 'Debes iniciar sesión.')
    g.admin = admin
    return admin


def admin_required(vista):
    """Para rutas sueltas. Todo el blueprint /api/admin ya lo verifica en before_request."""
    @wraps(vista)
    def envoltura(*args, **kwargs):
        cargar_admin()
        return vista(*args, **kwargs)
    return envoltura


_intentos: dict[str, deque] = defaultdict(deque)
_lock = Lock()


def limitar(max_intentos: int = 10, ventana_seg: int = 60):
    """Limita intentos por IP y endpoint (contador en memoria, suficiente para un solo servidor)."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            if current_app.config.get('TESTING'):
                return vista(*args, **kwargs)
            clave = f'{request.endpoint}:{request.remote_addr}'
            ahora = time.monotonic()
            with _lock:
                cola = _intentos[clave]
                while cola and ahora - cola[0] > ventana_seg:
                    cola.popleft()
                if len(cola) >= max_intentos:
                    raise ApiError(429, 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.')
                cola.append(ahora)
            return vista(*args, **kwargs)
        return envoltura
    return decorador
