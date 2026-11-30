"""Consultas del catálogo, compartidas entre la tienda pública y el panel admin."""
import re
from decimal import Decimal, InvalidOperation

from app.errores import ApiError
from app.services import precios
from app.validacion import a_bool

RE_FILTRO_ATRIBUTO = re.compile(r'attr_(\d+)_(min|max)')

ORDENES = {
    'nombre': 'p.nombre ASC',
    'precio_asc': 'precio_desde ASC, p.nombre ASC',
    'precio_desc': 'precio_desde DESC, p.nombre ASC',
    'recientes': 'p.creado_en DESC, p.id_producto DESC',
}

# Precio y nombre de la presentación predeterminada (o la de menor factor si no hay predeterminada)
_SUB_PRESENTACION = '''(SELECT {campo} FROM presentaciones pr
    WHERE pr.id_producto = p.id_producto AND pr.activo = 1
    ORDER BY pr.es_predeterminada DESC, pr.factor ASC LIMIT 1)'''

COLUMNAS_RESUMEN = f'''
    p.id_producto, p.codigo, p.nombre, p.id_categoria, c.nombre AS categoria, c.slug AS categoria_slug,
    p.marca, p.unidad_base, p.precio_base, p.stock, p.stock_minimo, p.imagen, p.destacado, p.activo,
    {_SUB_PRESENTACION.format(campo='COALESCE(pr.precio, ROUND(p.precio_base * pr.factor, 2))')} AS precio_desde,
    {_SUB_PRESENTACION.format(campo='pr.nombre')} AS presentacion_desde'''


def url_imagen(nombre: str | None) -> str | None:
    return f'/uploads/{nombre}' if nombre else None


def escapar_like(texto: str) -> str:
    return texto.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def buscar_productos(cur, args, pagina: int, por_pagina: int, offset: int, solo_activos: bool = True) -> tuple[list, int]:
    condiciones, params = [], []

    if solo_activos:
        condiciones.append('p.activo = 1 AND c.activo = 1')
    elif args.get('activo') in ('0', '1'):
        condiciones.append('p.activo = %s')
        params.append(int(args['activo']))

    q = (args.get('q') or '').strip()
    if q:
        condiciones.append('(p.nombre LIKE %s OR p.codigo LIKE %s)')
        patron = f'%{escapar_like(q)}%'
        params += [patron, patron]

    if args.get('categoria'):
        condiciones.append('c.slug = %s')
        params.append(args['categoria'])
    if args.get('id_categoria', '').isdigit():
        condiciones.append('p.id_categoria = %s')
        params.append(int(args['id_categoria']))

    if args.get('destacado') == '1':
        condiciones.append('p.destacado = 1')
    if args.get('stock_bajo') == '1':
        condiciones.append('p.stock <= p.stock_minimo')

    for clave, valor in args.items():
        m = RE_FILTRO_ATRIBUTO.fullmatch(clave)
        if not m or valor == '':
            continue
        try:
            numero = Decimal(valor)
        except InvalidOperation:
            raise ApiError(400, f'Valor inválido en el filtro "{clave}".')
        operador = '>=' if m.group(2) == 'min' else '<='
        condiciones.append(
            f'EXISTS (SELECT 1 FROM producto_atributos pa WHERE pa.id_producto = p.id_producto '
            f'AND pa.id_atributo = %s AND pa.valor {operador} %s)'
        )
        params += [int(m.group(1)), numero]

    orden = ORDENES.get(args.get('orden', 'nombre'))
    if not orden:
        raise ApiError(400, f'Orden inválido. Opciones: {", ".join(ORDENES)}.')

    where = ('WHERE ' + ' AND '.join(condiciones)) if condiciones else ''
    desde = 'FROM productos p JOIN categorias c ON c.id_categoria = p.id_categoria'

    cur.execute(f'SELECT COUNT(*) AS total {desde} {where}', params)
    total = cur.fetchone()['total']

    cur.execute(f'SELECT {COLUMNAS_RESUMEN} {desde} {where} ORDER BY {orden} LIMIT %s OFFSET %s',
                params + [por_pagina, offset])
    items = list(cur.fetchall())
    for p in items:
        p['imagen'] = url_imagen(p['imagen'])
    return a_bool(items, 'destacado', 'activo'), total


def obtener_producto(cur, id_producto: int, solo_activos: bool = True) -> dict:
    filtro = 'AND p.activo = 1 AND c.activo = 1' if solo_activos else ''
    cur.execute(
        f'''SELECT p.id_producto, p.codigo, p.nombre, p.descripcion, p.id_categoria, c.nombre AS categoria,
                   c.slug AS categoria_slug, p.marca, p.material, p.norma, p.unidad_base, p.precio_base,
                   p.stock, p.stock_minimo, p.peso_kg, p.imagen, p.destacado, p.activo, p.creado_en
            FROM productos p JOIN categorias c ON c.id_categoria = p.id_categoria
            WHERE p.id_producto = %s {filtro}''',
        (id_producto,),
    )
    producto = cur.fetchone()
    if not producto:
        raise ApiError(404, 'Producto no encontrado.')
    producto['imagen'] = url_imagen(producto['imagen'])

    cur.execute(
        '''SELECT a.id_atributo, a.nombre, a.unidad, pa.valor
           FROM producto_atributos pa JOIN atributos a ON a.id_atributo = pa.id_atributo
           WHERE pa.id_producto = %s ORDER BY a.orden, a.nombre''',
        (id_producto,),
    )
    producto['atributos'] = list(cur.fetchall())

    filtro_pres = 'AND activo = 1' if solo_activos else ''
    cur.execute(
        f'''SELECT id_presentacion, nombre, factor, precio AS precio_especial, es_predeterminada, activo
            FROM presentaciones WHERE id_producto = %s {filtro_pres}
            ORDER BY es_predeterminada DESC, factor ASC''',
        (id_producto,),
    )
    presentaciones = list(cur.fetchall())
    for pr in presentaciones:
        pr['precio'] = precios.precio_presentacion(producto['precio_base'], pr['factor'], pr['precio_especial'])
        pr['admite_decimales'] = precios.admite_decimales(producto['unidad_base'], pr['factor'])
        if solo_activos:
            pr.pop('precio_especial')
            pr.pop('activo')
    producto['presentaciones'] = a_bool(presentaciones, 'es_predeterminada', 'activo')
    return a_bool(producto, 'destacado', 'activo')
