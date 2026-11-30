"""Panel de administración: /api/admin/...

TODAS las rutas de este blueprint exigen sesión de administrador (before_request),
así no se puede olvidar proteger una ruta nueva.
"""
from flask import Blueprint

from app.auth_utils import cargar_admin

bp = Blueprint('admin', __name__, url_prefix='/api/admin')


@bp.before_request
def _exigir_admin():
    cargar_admin()


# Los módulos registran sus rutas en `bp` al importarse
from app.blueprints.admin import (  # noqa: E402,F401
    categorias,
    clientes,
    dashboard,
    inventario,
    pedidos,
    productos,
    reportes,
)
