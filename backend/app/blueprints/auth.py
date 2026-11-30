"""Login del administrador (único rol con cuenta)."""
from flask import Blueprint, g, session
from werkzeug.security import check_password_hash

from app.auth_utils import admin_required, limitar
from app.db import query_one
from app.errores import ApiError
from app.validacion import Validador, json_requerido

bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@bp.post('/login')
@limitar(max_intentos=10, ventana_seg=60)
def login():
    v = Validador(json_requerido())
    correo = v.correo('correo')
    password = v.texto('password', max_len=128)
    v.verificar()

    usuario = query_one('SELECT id_usuario, nombre, correo, password_hash FROM usuarios WHERE correo = %s AND activo = 1',
                        (correo,))
    if not usuario or not check_password_hash(usuario['password_hash'], password):
        raise ApiError(401, 'Correo o contraseña incorrectos.')

    session.clear()
    session['id_usuario'] = usuario['id_usuario']
    session.permanent = True
    return {'id_usuario': usuario['id_usuario'], 'nombre': usuario['nombre'], 'correo': usuario['correo']}


@bp.post('/logout')
def logout():
    session.clear()
    return {'ok': True}


@bp.get('/yo')
@admin_required
def yo():
    return g.admin
