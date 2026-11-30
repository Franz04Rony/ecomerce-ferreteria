from flask import g, request

from app.blueprints.admin import bp
from app.db import get_db, transaccion
from app.errores import ApiError
from app.services import pedidos as servicio
from app.services.catalogo import escapar_like
from app.validacion import Validador, json_requerido, paginacion, paginado, rango_fechas


@bp.get('/pedidos')
def admin_listar_pedidos():
    """Filtros: estado, tipo, desde, hasta (AAAA-MM-DD), q (código, documento o nombre)."""
    pagina, por_pagina, offset = paginacion(por_defecto=20)
    condiciones, params = [], []

    estado = request.args.get('estado')
    if estado:
        if estado not in servicio.ESTADOS:
            raise ApiError(400, 'Estado inválido.')
        condiciones.append('p.estado = %s')
        params.append(estado)
    tipo = request.args.get('tipo')
    if tipo:
        if tipo not in ('pedido', 'cotizacion'):
            raise ApiError(400, 'Tipo inválido.')
        condiciones.append('p.tipo = %s')
        params.append(tipo)
    desde, hasta = rango_fechas()
    if desde:
        condiciones.append('p.fecha >= %s')
        params.append(desde)
    if hasta:
        condiciones.append('p.fecha < %s')
        params.append(hasta)
    q = (request.args.get('q') or '').strip()
    if q:
        condiciones.append('(p.codigo LIKE %s OR c.numero_documento LIKE %s OR p.nombre_contacto LIKE %s)')
        patron = f'%{escapar_like(q)}%'
        params += [patron, patron, patron]

    where = ('WHERE ' + ' AND '.join(condiciones)) if condiciones else ''
    desde_sql = 'FROM pedidos p JOIN clientes c ON c.id_cliente = p.id_cliente'
    with get_db().cursor() as cur:
        cur.execute(f'SELECT COUNT(*) AS total {desde_sql} {where}', params)
        total = cur.fetchone()['total']
        cur.execute(
            f'''SELECT p.id_pedido, p.codigo, p.tipo, p.fecha, p.estado, p.subtotal, p.descuento, p.total,
                       p.nombre_contacto, p.telefono_contacto, c.tipo_documento, c.numero_documento
                {desde_sql} {where} ORDER BY p.fecha DESC, p.id_pedido DESC LIMIT %s OFFSET %s''',
            params + [por_pagina, offset],
        )
        items = list(cur.fetchall())
    return paginado(items, total, pagina, por_pagina)


@bp.get('/pedidos/<int:id_pedido>')
def admin_ver_pedido(id_pedido: int):
    with get_db().cursor() as cur:
        pedido = servicio.obtener_detalle(cur, id_pedido, para_admin=True)
        cur.execute('SELECT * FROM clientes WHERE id_cliente = %s', (pedido.pop('id_cliente'),))
        pedido['cliente'] = cur.fetchone()
        pedido['estados_siguientes'] = list(servicio.TRANSICIONES.get(pedido['estado'], ()))
    return pedido


@bp.patch('/pedidos/<int:id_pedido>/estado')
def admin_cambiar_estado(id_pedido: int):
    v = Validador(json_requerido())
    estado = v.opcion('estado', servicio.ESTADOS)
    comentario = v.texto('comentario', requerido=False, max_len=200)
    v.verificar()
    with transaccion() as cur:
        return servicio.cambiar_estado(cur, id_pedido, estado, g.admin['id_usuario'], comentario)


@bp.patch('/pedidos/<int:id_pedido>/descuento')
def admin_aplicar_descuento(id_pedido: int):
    v = Validador(json_requerido())
    descuento = v.decimal('descuento', minimo=0)
    v.verificar()
    with transaccion() as cur:
        return servicio.aplicar_descuento(cur, id_pedido, descuento)
