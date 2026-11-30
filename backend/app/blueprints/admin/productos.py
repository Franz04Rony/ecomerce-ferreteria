"""Productos, sus atributos técnicos, presentaciones (unidades de venta) y foto."""
import uuid
from pathlib import Path

from flask import current_app, g, request
from pymysql.err import IntegrityError

from app.blueprints.admin import bp
from app.db import get_db, query_one, transaccion
from app.errores import ApiError
from app.services import precios
from app.services.catalogo import buscar_productos, obtener_producto
from app.services.stock import registrar_movimiento
from app.validacion import Validador, json_requerido, paginacion, paginado

UNIDADES = tuple(precios.NOMBRE_UNIDAD)
EXTENSIONES_IMAGEN = {'jpg', 'jpeg', 'png', 'webp'}


def _leer_producto(datos: dict, es_nuevo: bool) -> dict:
    v = Validador(datos)
    p = {
        'codigo': (v.texto('codigo', max_len=30) or '').upper() or None,
        'nombre': v.texto('nombre', max_len=150, min_len=3),
        'descripcion': v.texto('descripcion', requerido=False, max_len=5000),
        'id_categoria': v.entero('id_categoria', minimo=1),
        'marca': v.texto('marca', requerido=False, max_len=60),
        'material': v.texto('material', requerido=False, max_len=60),
        'norma': v.texto('norma', requerido=False, max_len=60),
        'unidad_base': v.opcion('unidad_base', UNIDADES),
        'precio_base': v.decimal('precio_base', minimo=0, maximo=99999999),
        'stock_minimo': v.decimal('stock_minimo', requerido=False, minimo=0, decimales=3) or 0,
        'peso_kg': v.decimal('peso_kg', requerido=False, minimo=0, decimales=3),
        'destacado': v.booleano('destacado'),
        'activo': v.booleano('activo', por_defecto=True),
    }
    if es_nuevo:
        p['stock_inicial'] = v.decimal('stock_inicial', requerido=False, minimo=0, decimales=3) or 0

    atributos = datos.get('atributos', {})
    if not isinstance(atributos, dict):
        v.error('atributos', 'Debe ser un objeto {id_atributo: valor}.')
        atributos = {}
    p['atributos'] = {}
    va = Validador({str(k): val for k, val in atributos.items()}, prefijo='atributos.')
    for clave in va.datos:
        if not clave.isdigit():
            va.error(clave, 'Clave inválida.')
            continue
        valor = va.decimal(clave, requerido=False, minimo=0, decimales=3)
        if valor is not None:
            p['atributos'][int(clave)] = valor
    v.errores.update(va.errores)
    v.verificar()

    if not query_one('SELECT 1 FROM categorias WHERE id_categoria = %s', (p['id_categoria'],)):
        raise ApiError(400, 'Revisa los datos ingresados.', {'id_categoria': 'Categoría no encontrada.'})
    return p


def _guardar_atributos(cur, id_producto: int, id_categoria: int, atributos: dict) -> None:
    """Reemplaza los valores técnicos del producto. Solo acepta atributos de su categoría."""
    if atributos:
        marcadores = ', '.join(['%s'] * len(atributos))
        cur.execute(f'SELECT id_atributo FROM atributos WHERE id_categoria = %s AND id_atributo IN ({marcadores})',
                    [id_categoria, *atributos])
        validos = {f['id_atributo'] for f in cur.fetchall()}
        invalidos = [a for a in atributos if a not in validos]
        if invalidos:
            raise ApiError(400, 'Algunos atributos no pertenecen a la categoría del producto.',
                           {'atributos_invalidos': invalidos})
    cur.execute('DELETE FROM producto_atributos WHERE id_producto = %s', (id_producto,))
    if atributos:
        cur.executemany('INSERT INTO producto_atributos (id_producto, id_atributo, valor) VALUES (%s, %s, %s)',
                        [(id_producto, a, val) for a, val in atributos.items()])


def _existe_producto(id_producto: int) -> dict:
    producto = query_one('SELECT id_producto, unidad_base, imagen FROM productos WHERE id_producto = %s', (id_producto,))
    if not producto:
        raise ApiError(404, 'Producto no encontrado.')
    return producto


COLUMNAS = ('codigo', 'nombre', 'descripcion', 'id_categoria', 'marca', 'material', 'norma',
            'unidad_base', 'precio_base', 'stock_minimo', 'peso_kg', 'destacado', 'activo')


@bp.get('/productos')
def admin_listar_productos():
    """Filtros: q, id_categoria, activo=0|1, stock_bajo=1, orden. Incluye inactivos."""
    pagina, por_pagina, offset = paginacion(por_defecto=20)
    with get_db().cursor() as cur:
        items, total = buscar_productos(cur, request.args, pagina, por_pagina, offset, solo_activos=False)
    return paginado(items, total, pagina, por_pagina)


@bp.get('/productos/<int:id_producto>')
def admin_ver_producto(id_producto: int):
    with get_db().cursor() as cur:
        return obtener_producto(cur, id_producto, solo_activos=False)


@bp.post('/productos')
def admin_crear_producto():
    """Crea el producto con su presentación base (factor 1). El stock inicial queda como movimiento de entrada."""
    p = _leer_producto(json_requerido(), es_nuevo=True)
    try:
        with transaccion() as cur:
            cur.execute(f'INSERT INTO productos ({", ".join(COLUMNAS)}) VALUES ({", ".join(["%s"] * len(COLUMNAS))})',
                        [p[c] for c in COLUMNAS])
            id_producto = cur.lastrowid
            _guardar_atributos(cur, id_producto, p['id_categoria'], p['atributos'])
            cur.execute('INSERT INTO presentaciones (id_producto, nombre, factor, precio, es_predeterminada) '
                        'VALUES (%s, %s, 1, NULL, 1)', (id_producto, precios.NOMBRE_UNIDAD[p['unidad_base']]))
            if p['stock_inicial'] > 0:
                registrar_movimiento(cur, id_producto, 'entrada', p['stock_inicial'], 'Stock inicial', g.admin['id_usuario'])
    except IntegrityError:
        raise ApiError(409, 'Ya existe un producto con ese código.', {'codigo': 'Código repetido.'})
    with get_db().cursor() as cur:
        return obtener_producto(cur, id_producto, solo_activos=False), 201


@bp.put('/productos/<int:id_producto>')
def admin_editar_producto(id_producto: int):
    """Edita datos y ficha técnica. El stock NO se edita aquí: usar /inventario/movimientos."""
    actual = _existe_producto(id_producto)
    p = _leer_producto(json_requerido(), es_nuevo=False)
    if p['unidad_base'] != actual['unidad_base']:
        en_pedidos = query_one('SELECT 1 FROM detalle_pedido WHERE id_producto = %s LIMIT 1', (id_producto,))
        if en_pedidos:
            raise ApiError(409, 'No se puede cambiar la unidad base de un producto que ya tiene pedidos.',
                           {'unidad_base': 'No modificable.'})
    try:
        with transaccion() as cur:
            cur.execute(f'UPDATE productos SET {", ".join(f"{c} = %s" for c in COLUMNAS)} WHERE id_producto = %s',
                        [p[c] for c in COLUMNAS] + [id_producto])
            _guardar_atributos(cur, id_producto, p['id_categoria'], p['atributos'])
    except IntegrityError:
        raise ApiError(409, 'Ya existe un producto con ese código.', {'codigo': 'Código repetido.'})
    with get_db().cursor() as cur:
        return obtener_producto(cur, id_producto, solo_activos=False)


@bp.delete('/productos/<int:id_producto>')
def admin_desactivar_producto(id_producto: int):
    """Borrado lógico: el producto deja de verse en la tienda pero se conserva en pedidos antiguos."""
    _existe_producto(id_producto)
    with transaccion() as cur:
        cur.execute('UPDATE productos SET activo = 0 WHERE id_producto = %s', (id_producto,))
    return {'id_producto': id_producto, 'activo': False}


@bp.post('/productos/<int:id_producto>/imagen')
def admin_subir_imagen(id_producto: int):
    producto = _existe_producto(id_producto)
    archivo = request.files.get('imagen')
    if not archivo or not archivo.filename:
        raise ApiError(400, 'Adjunta una imagen en el campo "imagen".')
    extension = archivo.filename.rsplit('.', 1)[-1].lower() if '.' in archivo.filename else ''
    if extension not in EXTENSIONES_IMAGEN:
        raise ApiError(400, 'Formato no permitido. Usa JPG, PNG o WEBP.')

    carpeta = Path(current_app.config['UPLOAD_FOLDER'])
    nombre = f'producto-{id_producto}-{uuid.uuid4().hex[:12]}.{extension}'
    archivo.save(carpeta / nombre)
    with transaccion() as cur:
        cur.execute('UPDATE productos SET imagen = %s WHERE id_producto = %s', (nombre, id_producto))

    if producto['imagen']:
        (carpeta / producto['imagen']).unlink(missing_ok=True)
    return {'id_producto': id_producto, 'imagen': f'/uploads/{nombre}'}


# ---------------------------------------------------------------- presentaciones

def _leer_presentacion(datos: dict) -> dict:
    v = Validador(datos)
    pr = {
        'nombre': v.texto('nombre', max_len=40),
        'factor': v.decimal('factor', decimales=3, mayor_que_cero=True),
        'precio': v.decimal('precio', requerido=False, minimo=0),
        'es_predeterminada': v.booleano('es_predeterminada'),
    }
    v.verificar()
    return pr


def _marcar_predeterminada(cur, id_producto: int, id_presentacion: int) -> None:
    cur.execute('UPDATE presentaciones SET es_predeterminada = (id_presentacion = %s) WHERE id_producto = %s',
                (id_presentacion, id_producto))


@bp.get('/productos/<int:id_producto>/presentaciones')
def admin_listar_presentaciones(id_producto: int):
    with get_db().cursor() as cur:
        return {'items': obtener_producto(cur, id_producto, solo_activos=False)['presentaciones']}


@bp.post('/productos/<int:id_producto>/presentaciones')
def admin_crear_presentacion(id_producto: int):
    _existe_producto(id_producto)
    pr = _leer_presentacion(json_requerido())
    with transaccion() as cur:
        cur.execute('INSERT INTO presentaciones (id_producto, nombre, factor, precio, es_predeterminada) '
                    'VALUES (%s, %s, %s, %s, 0)', (id_producto, pr['nombre'], pr['factor'], pr['precio']))
        pr['id_presentacion'] = cur.lastrowid
        if pr['es_predeterminada']:
            _marcar_predeterminada(cur, id_producto, pr['id_presentacion'])
    return pr, 201


def _presentacion_de(id_producto: int, id_presentacion: int) -> dict:
    pr = query_one('SELECT * FROM presentaciones WHERE id_presentacion = %s AND id_producto = %s',
                   (id_presentacion, id_producto))
    if not pr:
        raise ApiError(404, 'Presentación no encontrada.')
    return pr


@bp.put('/productos/<int:id_producto>/presentaciones/<int:id_presentacion>')
def admin_editar_presentacion(id_producto: int, id_presentacion: int):
    _presentacion_de(id_producto, id_presentacion)
    pr = _leer_presentacion(json_requerido())
    with transaccion() as cur:
        cur.execute('UPDATE presentaciones SET nombre = %s, factor = %s, precio = %s, activo = 1 WHERE id_presentacion = %s',
                    (pr['nombre'], pr['factor'], pr['precio'], id_presentacion))
        if pr['es_predeterminada']:
            _marcar_predeterminada(cur, id_producto, id_presentacion)
    return {**pr, 'id_presentacion': id_presentacion}


@bp.delete('/productos/<int:id_producto>/presentaciones/<int:id_presentacion>')
def admin_desactivar_presentacion(id_producto: int, id_presentacion: int):
    actual = _presentacion_de(id_producto, id_presentacion)
    with transaccion() as cur:
        cur.execute('SELECT id_presentacion FROM presentaciones WHERE id_producto = %s AND activo = 1 '
                    'AND id_presentacion <> %s ORDER BY factor LIMIT 1', (id_producto, id_presentacion))
        otra = cur.fetchone()
        if not otra:
            raise ApiError(409, 'El producto debe tener al menos una presentación activa.')
        cur.execute('UPDATE presentaciones SET activo = 0, es_predeterminada = 0 WHERE id_presentacion = %s',
                    (id_presentacion,))
        if actual['es_predeterminada']:
            _marcar_predeterminada(cur, id_producto, otra['id_presentacion'])
    return {'id_presentacion': id_presentacion, 'activo': False}
