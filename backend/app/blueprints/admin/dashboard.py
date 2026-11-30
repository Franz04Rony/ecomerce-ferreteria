from app.blueprints.admin import bp
from app.db import query_all, query_one
from app.services.pedidos import ESTADOS_VENTA
from app.validacion import a_bool

_VENTA = f"tipo = 'pedido' AND estado IN ({', '.join(['%s'] * len(ESTADOS_VENTA))})"


@bp.get('/dashboard')
def dashboard():
    ventas = query_one(
        f'''SELECT
              COALESCE(SUM(CASE WHEN DATE(fecha) = CURDATE() THEN total END), 0) AS ventas_hoy,
              COUNT(CASE WHEN DATE(fecha) = CURDATE() THEN 1 END) AS pedidos_hoy,
              COALESCE(SUM(CASE WHEN fecha >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01') THEN total END), 0) AS ventas_mes,
              COUNT(CASE WHEN fecha >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01') THEN 1 END) AS pedidos_mes
            FROM pedidos WHERE {_VENTA}''',
        ESTADOS_VENTA,
    )
    pendientes = query_one(
        '''SELECT COUNT(CASE WHEN tipo = 'pedido' THEN 1 END) AS pedidos_pendientes,
                  COUNT(CASE WHEN tipo = 'cotizacion' THEN 1 END) AS cotizaciones_pendientes
           FROM pedidos WHERE estado = 'pendiente' '''
    )
    alertas = query_all(
        '''SELECT id_producto, codigo, nombre, unidad_base, stock, stock_minimo
           FROM productos WHERE activo = 1 AND stock <= stock_minimo
           ORDER BY (stock / NULLIF(stock_minimo, 0)) ASC, nombre LIMIT 20'''
    )
    ultimos = query_all(
        '''SELECT id_pedido, codigo, tipo, fecha, estado, total, nombre_contacto
           FROM pedidos ORDER BY fecha DESC, id_pedido DESC LIMIT 5'''
    )
    return {**ventas, **pendientes, 'alertas_stock': alertas, 'ultimos_pedidos': ultimos}
