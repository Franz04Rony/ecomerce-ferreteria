from flask import g, request

from app.blueprints.admin import bp
from app.db import get_db, query_one, transaccion
from app.errores import ApiError
from app.services.stock import TIPOS_MOVIMIENTO, registrar_movimiento
from app.validacion import Validador, json_requerido, paginacion, paginado, rango_fechas


@bp.get('/inventario/movimientos')
def admin_listar_movimientos():
    """Filtros: id_producto, tipo, desde, hasta."""
    pagina, por_pagina, offset = paginacion(por_defecto=30)
    condiciones, params = [], []
    id_producto = request.args.get('id_producto', type=int)
    if id_producto:
        condiciones.append('m.id_producto = %s')
        params.append(id_producto)
    tipo = request.args.get('tipo')
    if tipo:
        if tipo not in TIPOS_MOVIMIENTO:
            raise ApiError(400, 'Tipo inválido.')
        condiciones.append('m.tipo = %s')
        params.append(tipo)
    desde, hasta = rango_fechas()
    if desde:
        condiciones.append('m.fecha >= %s')
        params.append(desde)
    if hasta:
        condiciones.append('m.fecha < %s')
        params.append(hasta)

    where = ('WHERE ' + ' AND '.join(condiciones)) if condiciones else ''
    with get_db().cursor() as cur:
        cur.execute(f'SELECT COUNT(*) AS total FROM movimientos_inventario m {where}', params)
        total = cur.fetchone()['total']
        cur.execute(
            f'''SELECT m.id_movimiento, m.fecha, m.tipo, m.cantidad, m.stock_resultante, m.motivo,
                       m.id_producto, p.codigo, p.nombre AS producto, p.unidad_base,
                       m.id_pedido, pe.codigo AS codigo_pedido, u.nombre AS usuario
                FROM movimientos_inventario m
                JOIN productos p ON p.id_producto = m.id_producto
                JOIN usuarios u ON u.id_usuario = m.id_usuario
                LEFT JOIN pedidos pe ON pe.id_pedido = m.id_pedido
                {where} ORDER BY m.fecha DESC, m.id_movimiento DESC LIMIT %s OFFSET %s''',
            params + [por_pagina, offset],
        )
        items = list(cur.fetchall())
    return paginado(items, total, pagina, por_pagina)


@bp.post('/inventario/movimientos')
def admin_registrar_movimiento():
    """entrada: compra a proveedor | salida: merma, uso interno | ajuste: `cantidad` = stock real contado.
    Cantidades en UNIDAD BASE del producto (metros, kg, unidades...)."""
    v = Validador(json_requerido())
    id_producto = v.entero('id_producto', minimo=1)
    tipo = v.opcion('tipo', TIPOS_MOVIMIENTO)
    cantidad = v.decimal('cantidad', decimales=3, minimo=0, maximo=9999999)
    motivo = v.texto('motivo', max_len=150, min_len=3)
    v.verificar()
    if tipo != 'ajuste' and cantidad == 0:
        raise ApiError(400, 'Revisa los datos ingresados.', {'cantidad': 'Debe ser mayor que 0.'})
    if not query_one('SELECT 1 FROM productos WHERE id_producto = %s', (id_producto,)):
        raise ApiError(404, 'Producto no encontrado.')

    with transaccion() as cur:
        stock = registrar_movimiento(cur, id_producto, tipo, cantidad, motivo, g.admin['id_usuario'])
    return {'id_producto': id_producto, 'tipo': tipo, 'stock_resultante': stock}, 201
