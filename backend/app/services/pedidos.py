"""Reglas de negocio de pedidos y cotizaciones (backend.md §4, §4.1 y §5)."""
import re
import secrets
from decimal import Decimal

from app.errores import ApiError
from app.services import precios
from app.services.stock import registrar_movimiento
from app.validacion import Validador

ESTADOS = ('pendiente', 'confirmado', 'en_preparacion', 'despachado', 'entregado', 'cancelado', 'rechazado')

TRANSICIONES: dict[str, tuple[str, ...]] = {
    'pendiente': ('confirmado', 'rechazado', 'cancelado'),
    'confirmado': ('en_preparacion', 'cancelado'),
    'en_preparacion': ('despachado', 'cancelado'),
    'despachado': ('entregado',),
    'entregado': (),
    'cancelado': (),
    'rechazado': (),
}

# Estados en los que el stock de un pedido ya fue descontado
ESTADOS_CON_STOCK_DESCONTADO = {'confirmado', 'en_preparacion', 'despachado', 'entregado'}
# Estados que cuentan como venta en reportes y dashboard
ESTADOS_VENTA = tuple(ESTADOS_CON_STOCK_DESCONTADO)

ALFABETO_CODIGO = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'  # sin 0/O, 1/I/L
MAX_ITEMS = 50

RE_DNI = re.compile(r'\d{8}')
RE_RUC = re.compile(r'(10|15|17|20)\d{9}')
RE_CE = re.compile(r'[A-Za-z0-9]{8,12}')
RE_TELEFONO = re.compile(r'\d{9}')


# ---------------------------------------------------------------- utilidades

def generar_codigo(tipo: str) -> str:
    prefijo = 'COT' if tipo == 'cotizacion' else 'PED'
    return f'{prefijo}-' + ''.join(secrets.choice(ALFABETO_CODIGO) for _ in range(6))


def normalizar_codigo(codigo: str) -> str:
    return (codigo or '').strip().upper()


def transicion_permitida(actual: str, nuevo: str) -> bool:
    return nuevo in TRANSICIONES.get(actual, ())


# ---------------------------------------------------------------- carrito

def calcular_lineas(cur, items) -> dict:
    """Recalcula el carrito con precios de la BD. Nunca se usan precios enviados por el navegador.

    items: [{"id_presentacion": 1, "cantidad": 3}, ...]
    Devuelve {lineas, subtotal, total, avisos_stock}.
    """
    if not isinstance(items, list) or not items:
        raise ApiError(400, 'El carrito está vacío.')
    if len(items) > MAX_ITEMS:
        raise ApiError(400, f'Máximo {MAX_ITEMS} productos por pedido.')

    errores: dict[str, str] = {}
    cantidades: dict[int, Decimal] = {}  # id_presentacion → cantidad (se juntan duplicados)
    for i, item in enumerate(items):
        v = Validador(item if isinstance(item, dict) else {}, prefijo=f'items[{i}].')
        id_presentacion = v.entero('id_presentacion', minimo=1)
        cantidad = v.decimal('cantidad', decimales=3, mayor_que_cero=True, maximo=99999)
        errores.update(v.errores)
        if id_presentacion and cantidad and not v.errores:
            cantidades[id_presentacion] = cantidades.get(id_presentacion, Decimal(0)) + cantidad
    if errores:
        raise ApiError(400, 'Revisa los productos del carrito.', errores)

    ids = list(cantidades)
    marcadores = ', '.join(['%s'] * len(ids))
    cur.execute(
        f'''SELECT pr.id_presentacion, pr.nombre AS presentacion, pr.factor, pr.precio,
                   p.id_producto, p.codigo, p.nombre, p.unidad_base, p.precio_base, p.stock, p.imagen
            FROM presentaciones pr
            JOIN productos p ON p.id_producto = pr.id_producto
            WHERE pr.id_presentacion IN ({marcadores}) AND pr.activo = 1 AND p.activo = 1''',
        ids,
    )
    filas = {f['id_presentacion']: f for f in cur.fetchall()}

    no_disponibles = [i for i in ids if i not in filas]
    if no_disponibles:
        raise ApiError(400, 'Algunos productos del carrito ya no están disponibles.',
                       {'presentaciones_no_disponibles': no_disponibles})

    lineas, subtotal = [], Decimal(0)
    base_por_producto: dict[int, Decimal] = {}
    for id_presentacion, cantidad in cantidades.items():
        f = filas[id_presentacion]
        if cantidad != cantidad.to_integral_value() and not precios.admite_decimales(f['unidad_base'], f['factor']):
            raise ApiError(400, f'"{f["nombre"]}" ({f["presentacion"]}) solo se vende en cantidades enteras.',
                           {'id_presentacion': id_presentacion})
        precio_unitario = precios.precio_presentacion(f['precio_base'], f['factor'], f['precio'])
        sub = precios.redondear(precio_unitario * cantidad)
        base = precios.cantidad_base(cantidad, f['factor'])
        base_por_producto[f['id_producto']] = base_por_producto.get(f['id_producto'], Decimal(0)) + base
        subtotal += sub
        lineas.append({
            'id_producto': f['id_producto'],
            'id_presentacion': id_presentacion,
            'codigo': f['codigo'],
            'nombre': f['nombre'],
            'presentacion': f['presentacion'],
            'imagen': f'/uploads/{f["imagen"]}' if f['imagen'] else None,
            'cantidad': cantidad,
            'factor': f['factor'],
            'cantidad_base': base,
            'unidad_base': f['unidad_base'],
            'precio_unitario': precio_unitario,
            'subtotal': sub,
        })

    stock_por_producto = {f['id_producto']: (Decimal(f['stock']), f['nombre'], f['unidad_base']) for f in filas.values()}
    avisos = [
        {'id_producto': idp, 'nombre': stock_por_producto[idp][1], 'unidad_base': stock_por_producto[idp][2],
         'solicitado': base, 'disponible': stock_por_producto[idp][0]}
        for idp, base in base_por_producto.items() if base > stock_por_producto[idp][0]
    ]

    subtotal = precios.redondear(subtotal)
    return {'lineas': lineas, 'subtotal': subtotal, 'total': subtotal, 'avisos_stock': avisos}


# ---------------------------------------------------------------- cliente

def validar_cliente(datos) -> dict:
    v = Validador(datos if isinstance(datos, dict) else {}, prefijo='cliente.')
    tipo = v.opcion('tipo_documento', ('DNI', 'RUC', 'CE'))
    patrones = {'DNI': (RE_DNI, 'El DNI debe tener 8 dígitos.'),
                'RUC': (RE_RUC, 'El RUC debe tener 11 dígitos y empezar con 10, 15, 17 o 20.'),
                'CE': (RE_CE, 'El carné de extranjería debe tener entre 8 y 12 caracteres.')}
    patron, mensaje = patrones.get(tipo, (None, ''))
    cliente = {
        'tipo_documento': tipo,
        'numero_documento': v.texto('numero_documento', max_len=12, patron=patron, mensaje_patron=mensaje),
        'nombres': v.texto('nombres', max_len=100),
        'apellidos': v.texto('apellidos', requerido=tipo in ('DNI', 'CE'), max_len=100),
        'razon_social': v.texto('razon_social', requerido=tipo == 'RUC', max_len=150),
        'telefono': v.texto('telefono', max_len=9, patron=RE_TELEFONO, mensaje_patron='El teléfono debe tener 9 dígitos.'),
        'correo': v.correo('correo', requerido=False),
        'direccion': v.texto('direccion', max_len=200, min_len=5),
        'distrito': v.texto('distrito', max_len=60),
    }
    if cliente['numero_documento']:
        cliente['numero_documento'] = cliente['numero_documento'].upper()
    v.verificar()
    return cliente


def guardar_cliente(cur, c: dict) -> int:
    """Crea el cliente o actualiza sus datos si el documento ya existe (un registro por documento)."""
    cur.execute(
        '''INSERT INTO clientes (tipo_documento, numero_documento, nombres, apellidos, razon_social,
                                 telefono, correo, direccion, distrito)
           VALUES (%(tipo_documento)s, %(numero_documento)s, %(nombres)s, %(apellidos)s, %(razon_social)s,
                   %(telefono)s, %(correo)s, %(direccion)s, %(distrito)s)
           ON DUPLICATE KEY UPDATE
             id_cliente = LAST_INSERT_ID(id_cliente),
             tipo_documento = VALUES(tipo_documento), nombres = VALUES(nombres), apellidos = VALUES(apellidos),
             razon_social = VALUES(razon_social), telefono = VALUES(telefono),
             correo = COALESCE(VALUES(correo), correo), direccion = VALUES(direccion), distrito = VALUES(distrito)''',
        c,
    )
    if cur.lastrowid:
        return cur.lastrowid
    cur.execute('SELECT id_cliente FROM clientes WHERE numero_documento = %s', (c['numero_documento'],))
    return cur.fetchone()['id_cliente']


# ---------------------------------------------------------------- pedidos

def crear_pedido(cur, datos: dict) -> dict:
    v = Validador(datos)
    tipo = v.opcion('tipo', ('pedido', 'cotizacion'))
    observaciones = v.texto('observaciones', requerido=False, max_len=500)
    v.verificar()
    cliente = validar_cliente(datos.get('cliente'))

    calculo = calcular_lineas(cur, datos.get('items'))
    if tipo == 'pedido' and calculo['avisos_stock']:
        raise ApiError(409, 'Stock insuficiente para algunos productos. Puedes reducir la cantidad o solicitar una cotización.',
                       {'avisos_stock': calculo['avisos_stock']})

    id_cliente = guardar_cliente(cur, cliente)
    nombre_contacto = cliente['razon_social'] or f'{cliente["nombres"]} {cliente["apellidos"] or ""}'.strip()
    direccion = f'{cliente["direccion"]}, {cliente["distrito"]}'

    for _ in range(10):
        codigo = generar_codigo(tipo)
        cur.execute('SELECT 1 FROM pedidos WHERE codigo = %s', (codigo,))
        if not cur.fetchone():
            break
    else:
        raise RuntimeError('No se pudo generar un código de pedido único')

    cur.execute(
        '''INSERT INTO pedidos (codigo, tipo, id_cliente, subtotal, descuento, total,
                                nombre_contacto, telefono_contacto, direccion_entrega, observaciones)
           VALUES (%s, %s, %s, %s, 0, %s, %s, %s, %s, %s)''',
        (codigo, tipo, id_cliente, calculo['subtotal'], calculo['total'],
         nombre_contacto[:200], cliente['telefono'], direccion[:200], observaciones),
    )
    id_pedido = cur.lastrowid

    cur.executemany(
        '''INSERT INTO detalle_pedido (id_pedido, id_producto, id_presentacion, descripcion, cantidad, factor,
                                       cantidad_base, precio_unitario, subtotal)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)''',
        [(id_pedido, l['id_producto'], l['id_presentacion'], f'{l["nombre"]} - {l["presentacion"]}'[:200],
          l['cantidad'], l['factor'], l['cantidad_base'], l['precio_unitario'], l['subtotal'])
         for l in calculo['lineas']],
    )
    cur.execute('INSERT INTO pedido_estados (id_pedido, estado) VALUES (%s, %s)', (id_pedido, 'pendiente'))

    return {'id_pedido': id_pedido, 'codigo': codigo, 'tipo': tipo, 'total': calculo['total']}


def _bloquear_pedido(cur, id_pedido: int) -> dict:
    cur.execute('SELECT * FROM pedidos WHERE id_pedido = %s FOR UPDATE', (id_pedido,))
    pedido = cur.fetchone()
    if not pedido:
        raise ApiError(404, 'Pedido no encontrado.')
    return pedido


def _cantidades_por_producto(cur, id_pedido: int) -> list[dict]:
    cur.execute(
        '''SELECT id_producto, SUM(cantidad_base) AS cantidad
           FROM detalle_pedido WHERE id_pedido = %s
           GROUP BY id_producto ORDER BY id_producto''',  # orden fijo: evita bloqueos cruzados
        (id_pedido,),
    )
    return list(cur.fetchall())


def cambiar_estado(cur, id_pedido: int, nuevo: str, id_usuario: int, comentario: str | None = None) -> dict:
    pedido = _bloquear_pedido(cur, id_pedido)
    actual = pedido['estado']
    if not transicion_permitida(actual, nuevo):
        raise ApiError(409, f'No se puede pasar de "{actual}" a "{nuevo}".',
                       {'estado_actual': actual, 'permitidos': list(TRANSICIONES.get(actual, ()))})

    if pedido['tipo'] == 'pedido':
        if nuevo == 'confirmado':
            lineas = _cantidades_por_producto(cur, id_pedido)
            # Primero se valida todo (con las filas bloqueadas) y luego se descuenta
            faltantes = []
            for l in lineas:
                cur.execute('SELECT nombre, stock FROM productos WHERE id_producto = %s FOR UPDATE', (l['id_producto'],))
                p = cur.fetchone()
                if Decimal(p['stock']) < Decimal(l['cantidad']):
                    faltantes.append({'id_producto': l['id_producto'], 'nombre': p['nombre'],
                                      'solicitado': l['cantidad'], 'disponible': p['stock']})
            if faltantes:
                raise ApiError(409, 'No hay stock suficiente para confirmar el pedido.', {'avisos_stock': faltantes})
            for l in lineas:
                registrar_movimiento(cur, l['id_producto'], 'salida', l['cantidad'],
                                     f'Venta {pedido["codigo"]}', id_usuario, id_pedido)

        elif nuevo == 'cancelado' and actual in ESTADOS_CON_STOCK_DESCONTADO:
            for l in _cantidades_por_producto(cur, id_pedido):
                registrar_movimiento(cur, l['id_producto'], 'entrada', l['cantidad'],
                                     f'Devolución por cancelación {pedido["codigo"]}', id_usuario, id_pedido)

    cur.execute('UPDATE pedidos SET estado = %s WHERE id_pedido = %s', (nuevo, id_pedido))
    cur.execute('INSERT INTO pedido_estados (id_pedido, estado, comentario, id_usuario) VALUES (%s, %s, %s, %s)',
                (id_pedido, nuevo, comentario, id_usuario))
    return {'id_pedido': id_pedido, 'estado_anterior': actual, 'estado': nuevo}


def aplicar_descuento(cur, id_pedido: int, descuento: Decimal) -> dict:
    pedido = _bloquear_pedido(cur, id_pedido)
    if not TRANSICIONES.get(pedido['estado']):
        raise ApiError(409, 'No se puede modificar un pedido finalizado.')
    if descuento > pedido['subtotal']:
        raise ApiError(400, 'El descuento no puede ser mayor que el subtotal.',
                       {'descuento': 'Debe ser menor o igual al subtotal.'})
    total = precios.redondear(Decimal(pedido['subtotal']) - descuento)
    cur.execute('UPDATE pedidos SET descuento = %s, total = %s WHERE id_pedido = %s', (descuento, total, id_pedido))
    return {'id_pedido': id_pedido, 'subtotal': pedido['subtotal'], 'descuento': descuento, 'total': total}


def obtener_detalle(cur, id_pedido: int, para_admin: bool = False) -> dict:
    cur.execute(
        '''SELECT id_pedido, codigo, tipo, fecha, estado, subtotal, descuento, total,
                  nombre_contacto, telefono_contacto, direccion_entrega, observaciones, id_cliente
           FROM pedidos WHERE id_pedido = %s''',
        (id_pedido,),
    )
    pedido = cur.fetchone()
    if not pedido:
        raise ApiError(404, 'Pedido no encontrado.')

    cur.execute(
        '''SELECT id_detalle, id_producto, id_presentacion, descripcion, cantidad, factor, cantidad_base,
                  precio_unitario, subtotal
           FROM detalle_pedido WHERE id_pedido = %s ORDER BY id_detalle''',
        (id_pedido,),
    )
    pedido['lineas'] = list(cur.fetchall())

    cur.execute(
        '''SELECT pe.estado, pe.comentario, pe.fecha, u.nombre AS usuario
           FROM pedido_estados pe LEFT JOIN usuarios u ON u.id_usuario = pe.id_usuario
           WHERE pe.id_pedido = %s ORDER BY pe.fecha, pe.id''',
        (id_pedido,),
    )
    estados = list(cur.fetchall())
    if not para_admin:
        for e in estados:
            e.pop('usuario', None)
        pedido.pop('id_cliente', None)
    pedido['historial'] = estados
    return pedido
