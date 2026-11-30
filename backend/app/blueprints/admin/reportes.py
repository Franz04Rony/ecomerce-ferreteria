"""Reportes de ventas. Cuentan como venta los pedidos confirmados, en preparación, despachados o entregados."""
from datetime import datetime, timedelta

from flask import request

from app.blueprints.admin import bp
from app.db import query_all
from app.errores import ApiError
from app.services.pedidos import ESTADOS_VENTA
from app.validacion import rango_fechas

_EN_VENTA = ', '.join(['%s'] * len(ESTADOS_VENTA))


def _periodo() -> tuple[datetime, datetime]:
    """Por defecto, los últimos 30 días."""
    desde, hasta = rango_fechas()
    hoy = datetime.combine(datetime.now().date(), datetime.min.time())
    hasta = hasta or hoy + timedelta(days=1)
    desde = desde or hasta - timedelta(days=30)
    if desde >= hasta:
        raise ApiError(400, '"desde" debe ser anterior a "hasta".')
    return desde, hasta


@bp.get('/reportes/ventas')
def admin_reporte_ventas():
    """?desde=&hasta=&agrupar=dia|mes"""
    agrupar = request.args.get('agrupar', 'dia')
    formatos = {'dia': '%%Y-%%m-%%d', 'mes': '%%Y-%%m'}
    if agrupar not in formatos:
        raise ApiError(400, 'agrupar debe ser "dia" o "mes".')
    desde, hasta = _periodo()
    filas = query_all(
        f'''SELECT DATE_FORMAT(fecha, '{formatos[agrupar]}') AS periodo,
                   COUNT(*) AS pedidos, SUM(total) AS ventas, SUM(descuento) AS descuentos
            FROM pedidos
            WHERE tipo = 'pedido' AND estado IN ({_EN_VENTA}) AND fecha >= %s AND fecha < %s
            GROUP BY periodo ORDER BY periodo''',
        [*ESTADOS_VENTA, desde, hasta],
    )
    return {
        'desde': desde.date(), 'hasta': (hasta - timedelta(days=1)).date(), 'agrupar': agrupar,
        'items': filas,
        'total_ventas': sum((f['ventas'] for f in filas), 0),
        'total_pedidos': sum(f['pedidos'] for f in filas),
    }


@bp.get('/reportes/top-productos')
def admin_reporte_top_productos():
    """?desde=&hasta=&limite=10 — productos más vendidos por importe."""
    limite = min(max(request.args.get('limite', 10, type=int), 1), 50)
    desde, hasta = _periodo()
    filas = query_all(
        f'''SELECT d.id_producto, pr.codigo, pr.nombre, pr.unidad_base,
                   SUM(d.cantidad_base) AS cantidad_base, SUM(d.subtotal) AS importe, COUNT(DISTINCT p.id_pedido) AS pedidos
            FROM detalle_pedido d
            JOIN pedidos p ON p.id_pedido = d.id_pedido
            JOIN productos pr ON pr.id_producto = d.id_producto
            WHERE p.tipo = 'pedido' AND p.estado IN ({_EN_VENTA}) AND p.fecha >= %s AND p.fecha < %s
            GROUP BY d.id_producto, pr.codigo, pr.nombre, pr.unidad_base
            ORDER BY importe DESC LIMIT %s''',
        [*ESTADOS_VENTA, desde, hasta, limite],
    )
    return {'desde': desde.date(), 'hasta': (hasta - timedelta(days=1)).date(), 'items': filas}
