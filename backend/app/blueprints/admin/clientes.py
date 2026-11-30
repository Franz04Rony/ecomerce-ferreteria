from flask import request

from app.blueprints.admin import bp
from app.db import get_db
from app.errores import ApiError
from app.services.catalogo import escapar_like
from app.services.pedidos import ESTADOS_VENTA
from app.validacion import paginacion, paginado

_EN_VENTA = ', '.join(['%s'] * len(ESTADOS_VENTA))


@bp.get('/clientes')
def admin_listar_clientes():
    """Filtro q: documento, nombres, apellidos o razón social."""
    pagina, por_pagina, offset = paginacion(por_defecto=20)
    condiciones, params = [], []
    q = (request.args.get('q') or '').strip()
    if q:
        patron = f'%{escapar_like(q)}%'
        condiciones.append('(c.numero_documento LIKE %s OR c.nombres LIKE %s OR c.apellidos LIKE %s OR c.razon_social LIKE %s)')
        params += [patron] * 4
    where = ('WHERE ' + ' AND '.join(condiciones)) if condiciones else ''

    with get_db().cursor() as cur:
        cur.execute(f'SELECT COUNT(*) AS total FROM clientes c {where}', params)
        total = cur.fetchone()['total']
        cur.execute(
            f'''SELECT c.id_cliente, c.tipo_documento, c.numero_documento, c.nombres, c.apellidos, c.razon_social,
                       c.telefono, c.correo, c.distrito, c.creado_en,
                       COUNT(p.id_pedido) AS total_pedidos,
                       COALESCE(SUM(CASE WHEN p.tipo = 'pedido' AND p.estado IN ({_EN_VENTA}) THEN p.total END), 0) AS total_comprado,
                       MAX(p.fecha) AS ultimo_pedido
                FROM clientes c LEFT JOIN pedidos p ON p.id_cliente = c.id_cliente
                {where}
                GROUP BY c.id_cliente, c.tipo_documento, c.numero_documento, c.nombres, c.apellidos, c.razon_social,
                         c.telefono, c.correo, c.distrito, c.creado_en
                ORDER BY ultimo_pedido DESC LIMIT %s OFFSET %s''',
            [*ESTADOS_VENTA, *params, por_pagina, offset],
        )
        items = list(cur.fetchall())
    return paginado(items, total, pagina, por_pagina)


@bp.get('/clientes/<int:id_cliente>')
def admin_ver_cliente(id_cliente: int):
    with get_db().cursor() as cur:
        cur.execute('SELECT * FROM clientes WHERE id_cliente = %s', (id_cliente,))
        cliente = cur.fetchone()
        if not cliente:
            raise ApiError(404, 'Cliente no encontrado.')
        cur.execute(
            '''SELECT id_pedido, codigo, tipo, fecha, estado, total
               FROM pedidos WHERE id_cliente = %s ORDER BY fecha DESC''',
            (id_cliente,),
        )
        cliente['pedidos'] = list(cur.fetchall())
    return cliente
