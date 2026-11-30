"""Pedidos del cliente, sin cuenta (backend.md §4.1)."""
from flask import Blueprint

from app.auth_utils import limitar
from app.db import get_db, transaccion
from app.errores import ApiError
from app.services import pedidos as servicio
from app.validacion import Validador, json_requerido

bp = Blueprint('pedidos', __name__, url_prefix='/api/pedidos')


@bp.post('/validar')
def validar_carrito():
    """Recalcula el carrito con precios y stock reales. No guarda nada."""
    datos = json_requerido()
    with get_db().cursor() as cur:
        return servicio.calcular_lineas(cur, datos.get('items'))


@bp.post('')
@limitar(max_intentos=10, ventana_seg=60)
def crear_pedido():
    datos = json_requerido()
    with transaccion() as cur:
        resultado = servicio.crear_pedido(cur, datos)
    return resultado, 201


@bp.post('/consulta')
@limitar(max_intentos=10, ventana_seg=60)
def consultar_pedido():
    v = Validador(json_requerido())
    codigo = servicio.normalizar_codigo(v.texto('codigo', max_len=12))
    documento = (v.texto('numero_documento', max_len=12) or '').upper()
    v.verificar()

    with get_db().cursor() as cur:
        cur.execute(
            '''SELECT p.id_pedido FROM pedidos p JOIN clientes c ON c.id_cliente = p.id_cliente
               WHERE p.codigo = %s AND c.numero_documento = %s''',
            (codigo, documento),
        )
        fila = cur.fetchone()
        if not fila:
            # Mensaje genérico: no revela si el código existe o si falló el documento
            raise ApiError(404, 'No encontramos un pedido con esos datos. Revisa el código y tu documento.')
        return servicio.obtener_detalle(cur, fila['id_pedido'], para_admin=False)
