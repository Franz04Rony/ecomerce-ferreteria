"""Movimientos de inventario. Toda variación de stock pasa por aquí y deja rastro."""
from decimal import Decimal

from app.errores import ApiError

TIPOS_MOVIMIENTO = ('entrada', 'salida', 'ajuste')


def registrar_movimiento(cur, id_producto: int, tipo: str, cantidad: Decimal, motivo: str,
                         id_usuario: int, id_pedido: int | None = None) -> Decimal:
    """Aplica un movimiento y devuelve el stock resultante. Debe llamarse dentro de una transacción.

    - entrada: suma `cantidad`
    - salida:  resta `cantidad` (no puede dejar stock negativo)
    - ajuste:  `cantidad` es el stock real contado; se guarda la diferencia absoluta
    Todas las cantidades están en UNIDAD BASE del producto.
    """
    cur.execute('SELECT stock, nombre FROM productos WHERE id_producto = %s FOR UPDATE', (id_producto,))
    producto = cur.fetchone()
    if not producto:
        raise ApiError(404, 'Producto no encontrado.')

    actual = Decimal(producto['stock'])
    cantidad = Decimal(cantidad)

    if tipo == 'entrada':
        nuevo, registrada = actual + cantidad, cantidad
    elif tipo == 'salida':
        nuevo, registrada = actual - cantidad, cantidad
        if nuevo < 0:
            raise ApiError(409, f'Stock insuficiente de "{producto["nombre"]}".',
                           {'id_producto': id_producto, 'disponible': actual, 'solicitado': cantidad})
    elif tipo == 'ajuste':
        nuevo, registrada = cantidad, abs(cantidad - actual)
    else:
        raise ValueError(f'Tipo de movimiento inválido: {tipo}')

    if nuevo < 0:
        raise ApiError(400, 'El stock no puede ser negativo.')

    cur.execute('UPDATE productos SET stock = %s WHERE id_producto = %s', (nuevo, id_producto))
    cur.execute(
        'INSERT INTO movimientos_inventario (id_producto, tipo, cantidad, stock_resultante, motivo, id_pedido, id_usuario) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s)',
        (id_producto, tipo, registrada, nuevo, motivo[:150], id_pedido, id_usuario),
    )
    return nuevo
