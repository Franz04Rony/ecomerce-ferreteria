"""Categorías y sus atributos técnicos (definen la ficha y los filtros del catálogo)."""
import re
import unicodedata

from flask import request
from pymysql.err import IntegrityError

from app.blueprints.admin import bp
from app.db import query_all, query_one, transaccion
from app.errores import ApiError
from app.validacion import Validador, a_bool, json_requerido


def generar_slug(texto: str) -> str:
    sin_tildes = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', sin_tildes.lower()).strip('-')[:80]


def _leer_categoria(datos: dict) -> dict:
    v = Validador(datos)
    c = {
        'nombre': v.texto('nombre', max_len=80, min_len=2),
        'descripcion': v.texto('descripcion', requerido=False, max_len=2000),
        'activo': v.booleano('activo', por_defecto=True),
    }
    v.verificar()
    c['slug'] = generar_slug(c['nombre'])
    return c


def _existe_categoria(id_categoria: int) -> None:
    if not query_one('SELECT 1 FROM categorias WHERE id_categoria = %s', (id_categoria,)):
        raise ApiError(404, 'Categoría no encontrada.')


@bp.get('/categorias')
def admin_listar_categorias():
    categorias = query_all(
        '''SELECT c.id_categoria, c.nombre, c.slug, c.descripcion, c.imagen, c.activo,
                  (SELECT COUNT(*) FROM productos p WHERE p.id_categoria = c.id_categoria) AS total_productos
           FROM categorias c ORDER BY c.nombre'''
    )
    atributos = a_bool(query_all('SELECT * FROM atributos ORDER BY orden, nombre'), 'filtrable')
    for c in categorias:
        c['atributos'] = [a for a in atributos if a['id_categoria'] == c['id_categoria']]
    return {'items': a_bool(categorias, 'activo')}


@bp.post('/categorias')
def admin_crear_categoria():
    c = _leer_categoria(json_requerido())
    try:
        with transaccion() as cur:
            cur.execute('INSERT INTO categorias (nombre, slug, descripcion, activo) VALUES (%s, %s, %s, %s)',
                        (c['nombre'], c['slug'], c['descripcion'], c['activo']))
            c['id_categoria'] = cur.lastrowid
    except IntegrityError:
        raise ApiError(409, 'Ya existe una categoría con ese nombre.')
    return c, 201


@bp.put('/categorias/<int:id_categoria>')
def admin_editar_categoria(id_categoria: int):
    _existe_categoria(id_categoria)
    c = _leer_categoria(json_requerido())
    try:
        with transaccion() as cur:
            cur.execute('UPDATE categorias SET nombre = %s, slug = %s, descripcion = %s, activo = %s WHERE id_categoria = %s',
                        (c['nombre'], c['slug'], c['descripcion'], c['activo'], id_categoria))
    except IntegrityError:
        raise ApiError(409, 'Ya existe una categoría con ese nombre.')
    return {**c, 'id_categoria': id_categoria}


@bp.delete('/categorias/<int:id_categoria>')
def admin_desactivar_categoria(id_categoria: int):
    _existe_categoria(id_categoria)
    activos = query_one('SELECT COUNT(*) AS n FROM productos WHERE id_categoria = %s AND activo = 1', (id_categoria,))['n']
    if activos:
        raise ApiError(409, f'La categoría tiene {activos} producto(s) activo(s). Desactívalos o muévelos primero.')
    with transaccion() as cur:
        cur.execute('UPDATE categorias SET activo = 0 WHERE id_categoria = %s', (id_categoria,))
    return {'id_categoria': id_categoria, 'activo': False}


# ---------------------------------------------------------------- atributos

def _leer_atributo(datos: dict, con_categoria: bool) -> dict:
    v = Validador(datos)
    a = {
        'nombre': v.texto('nombre', max_len=50),
        'unidad': v.texto('unidad', max_len=10),
        'filtrable': v.booleano('filtrable', por_defecto=True),
        'orden': v.entero('orden', requerido=False, minimo=0) or 0,
    }
    if con_categoria:
        a['id_categoria'] = v.entero('id_categoria', minimo=1)
    v.verificar()
    return a


@bp.get('/atributos')
def admin_listar_atributos():
    id_categoria = request.args.get('id_categoria', type=int)
    if id_categoria:
        filas = query_all('SELECT * FROM atributos WHERE id_categoria = %s ORDER BY orden, nombre', (id_categoria,))
    else:
        filas = query_all('SELECT * FROM atributos ORDER BY id_categoria, orden, nombre')
    return {'items': a_bool(filas, 'filtrable')}


@bp.post('/atributos')
def admin_crear_atributo():
    a = _leer_atributo(json_requerido(), con_categoria=True)
    _existe_categoria(a['id_categoria'])
    try:
        with transaccion() as cur:
            cur.execute('INSERT INTO atributos (id_categoria, nombre, unidad, filtrable, orden) VALUES (%s, %s, %s, %s, %s)',
                        (a['id_categoria'], a['nombre'], a['unidad'], a['filtrable'], a['orden']))
            a['id_atributo'] = cur.lastrowid
    except IntegrityError:
        raise ApiError(409, 'La categoría ya tiene un atributo con ese nombre.')
    return a, 201


@bp.put('/atributos/<int:id_atributo>')
def admin_editar_atributo(id_atributo: int):
    if not query_one('SELECT 1 FROM atributos WHERE id_atributo = %s', (id_atributo,)):
        raise ApiError(404, 'Atributo no encontrado.')
    a = _leer_atributo(json_requerido(), con_categoria=False)
    try:
        with transaccion() as cur:
            cur.execute('UPDATE atributos SET nombre = %s, unidad = %s, filtrable = %s, orden = %s WHERE id_atributo = %s',
                        (a['nombre'], a['unidad'], a['filtrable'], a['orden'], id_atributo))
    except IntegrityError:
        raise ApiError(409, 'La categoría ya tiene un atributo con ese nombre.')
    return {**a, 'id_atributo': id_atributo}


@bp.delete('/atributos/<int:id_atributo>')
def admin_eliminar_atributo(id_atributo: int):
    """Elimina el atributo y sus valores en los productos (ON DELETE CASCADE)."""
    with transaccion() as cur:
        cur.execute('DELETE FROM atributos WHERE id_atributo = %s', (id_atributo,))
        if cur.rowcount == 0:
            raise ApiError(404, 'Atributo no encontrado.')
    return {'id_atributo': id_atributo, 'eliminado': True}
