"""Carga o actualiza productos desde archivos JSON de database/catalogo/.

Uso (desde backend/, con la BD ya creada por init_db.py):
    python database/cargar_catalogo.py                      # todos los .json de database/catalogo/
    python database/cargar_catalogo.py catalogo/angulos.json  # solo ese archivo
    python database/cargar_catalogo.py --simular             # muestra qué haría, sin guardar nada

Se puede ejecutar varias veces sin duplicar nada:
- Categoría: se busca por "slug"; si no existe se crea.
- Atributos: se buscan por nombre dentro de la categoría; si no existen se crean.
- Productos: se buscan por "codigo". Si existen se ACTUALIZAN sus datos, ficha técnica y presentaciones.
  El stock NO se toca en productos existentes: "stock_inicial" solo se usa al crearlos
  (y queda registrado como movimiento de entrada). Para cambiar stock usar el panel / inventario.

Formato del archivo:
{
  "categoria": {"slug": "angulos", "nombre": "Ángulos", "descripcion": "...",
                "atributos": [{"nombre": "Alas", "unidad": "mm", "filtrable": true, "orden": 1}, ...]},
  "comunes":   {campos que se repiten en todos los productos: descripcion, marca, material, norma...},
  "productos": [{"codigo": "...", "nombre": "...", "unidad_base": "metro", "precio_base": 12.5,
                 "stock_inicial": 120, "stock_minimo": 60, "peso_kg": 2.45, "destacado": false,
                 "atributos": {"Alas": 50.8, "Espesor": 3.18},
                 "presentaciones": [{"nombre": "Barra de 6 m", "factor": 6, "precio": null, "es_predeterminada": true}]}]
}
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

import pymysql
import pymysql.cursors

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA.parent))  # para importar app.services

from init_db import conectar  # noqa: E402
from app.services.precios import NOMBRE_UNIDAD  # noqa: E402
from app.services.stock import registrar_movimiento  # noqa: E402

CAMPOS_PRODUCTO = ('nombre', 'descripcion', 'marca', 'material', 'norma', 'unidad_base',
                   'precio_base', 'stock_minimo', 'peso_kg', 'destacado', 'activo')


class ErrorCatalogo(Exception):
    pass


def dec(valor, campo, codigo, minimo=0, permitir_nulo=False):
    if valor is None and permitir_nulo:
        return None
    try:
        numero = Decimal(str(valor))
    except Exception:
        raise ErrorCatalogo(f'{codigo}: "{campo}" debe ser un número (recibido {valor!r})')
    if numero < minimo:
        raise ErrorCatalogo(f'{codigo}: "{campo}" debe ser >= {minimo}')
    return numero


def preparar_producto(crudo: dict, comunes: dict, atributos_validos: set) -> dict:
    p = {**comunes, **crudo}
    codigo = str(p.get('codigo') or '').strip().upper()
    if not codigo or len(codigo) > 30:
        raise ErrorCatalogo(f'Producto sin código válido: {crudo.get("nombre")!r}')
    if not p.get('nombre') or len(p['nombre']) > 150:
        raise ErrorCatalogo(f'{codigo}: "nombre" obligatorio (máx. 150 caracteres)')
    if p.get('unidad_base') not in NOMBRE_UNIDAD:
        raise ErrorCatalogo(f'{codigo}: "unidad_base" debe ser una de {list(NOMBRE_UNIDAD)}')
    for campo, maximo in (('marca', 60), ('material', 60), ('norma', 60)):
        if p.get(campo) and len(p[campo]) > maximo:
            raise ErrorCatalogo(f'{codigo}: "{campo}" supera {maximo} caracteres')

    desconocidos = set(p.get('atributos', {})) - atributos_validos
    if desconocidos:
        raise ErrorCatalogo(f'{codigo}: atributos que no existen en la categoría: {sorted(desconocidos)}')

    presentaciones = p.get('presentaciones') or [{'nombre': NOMBRE_UNIDAD[p['unidad_base']], 'factor': 1,
                                                  'es_predeterminada': True}]
    if sum(bool(pr.get('es_predeterminada')) for pr in presentaciones) != 1:
        raise ErrorCatalogo(f'{codigo}: debe haber exactamente una presentación con "es_predeterminada": true')

    return {
        'codigo': codigo,
        'nombre': p['nombre'].strip(),
        'descripcion': p.get('descripcion'),
        'marca': p.get('marca'),
        'material': p.get('material'),
        'norma': p.get('norma'),
        'unidad_base': p['unidad_base'],
        'precio_base': dec(p.get('precio_base'), 'precio_base', codigo),
        'stock_minimo': dec(p.get('stock_minimo', 0), 'stock_minimo', codigo),
        'peso_kg': dec(p.get('peso_kg'), 'peso_kg', codigo, permitir_nulo=True),
        'destacado': bool(p.get('destacado', False)),
        'activo': bool(p.get('activo', True)),
        'stock_inicial': dec(p.get('stock_inicial', 0), 'stock_inicial', codigo),
        'atributos': {n: dec(v, f'atributos.{n}', codigo) for n, v in p.get('atributos', {}).items()},
        'presentaciones': [{
            'nombre': str(pr['nombre'])[:40],
            'factor': dec(pr.get('factor'), f'presentación {pr.get("nombre")} factor', codigo, minimo=Decimal('0.001')),
            'precio': dec(pr.get('precio'), f'presentación {pr.get("nombre")} precio', codigo, permitir_nulo=True),
            'es_predeterminada': bool(pr.get('es_predeterminada')),
        } for pr in presentaciones],
    }


def cargar_categoria(cur, cat: dict) -> tuple[int, dict]:
    cur.execute('SELECT id_categoria FROM categorias WHERE slug = %s', (cat['slug'],))
    fila = cur.fetchone()
    if fila:
        id_categoria = fila['id_categoria']
        if cat.get('descripcion'):
            cur.execute('UPDATE categorias SET descripcion = %s WHERE id_categoria = %s', (cat['descripcion'], id_categoria))
    else:
        cur.execute('INSERT INTO categorias (nombre, slug, descripcion) VALUES (%s, %s, %s)',
                    (cat['nombre'], cat['slug'], cat.get('descripcion')))
        id_categoria = cur.lastrowid
        print(f'  + categoría nueva: {cat["nombre"]}')

    for a in cat.get('atributos', []):
        cur.execute('SELECT id_atributo FROM atributos WHERE id_categoria = %s AND nombre = %s', (id_categoria, a['nombre']))
        fila = cur.fetchone()
        valores = (a['unidad'], bool(a.get('filtrable', True)), int(a.get('orden', 0)))
        if fila:
            cur.execute('UPDATE atributos SET unidad = %s, filtrable = %s, orden = %s WHERE id_atributo = %s',
                        (*valores, fila['id_atributo']))
        else:
            cur.execute('INSERT INTO atributos (unidad, filtrable, orden, id_categoria, nombre) VALUES (%s, %s, %s, %s, %s)',
                        (*valores, id_categoria, a['nombre']))
            print(f'  + atributo nuevo: {a["nombre"]} ({a["unidad"]})')

    cur.execute('SELECT id_atributo, nombre FROM atributos WHERE id_categoria = %s', (id_categoria,))
    return id_categoria, {f['nombre']: f['id_atributo'] for f in cur.fetchall()}


def cargar_producto(cur, p: dict, id_categoria: int, atributos: dict, id_admin: int) -> str:
    cur.execute('SELECT id_producto FROM productos WHERE codigo = %s', (p['codigo'],))
    fila = cur.fetchone()
    valores = [p[c] for c in CAMPOS_PRODUCTO] + [id_categoria]
    if fila:
        id_producto, accion = fila['id_producto'], 'actualizado'
        cur.execute(f'UPDATE productos SET {", ".join(f"{c} = %s" for c in CAMPOS_PRODUCTO)}, id_categoria = %s '
                    'WHERE id_producto = %s', valores + [id_producto])
    else:
        accion = 'creado'
        cur.execute(f'INSERT INTO productos ({", ".join(CAMPOS_PRODUCTO)}, id_categoria, codigo) '
                    f'VALUES ({", ".join(["%s"] * (len(CAMPOS_PRODUCTO) + 2))})', valores + [p['codigo']])
        id_producto = cur.lastrowid
        if p['stock_inicial'] > 0:
            registrar_movimiento(cur, id_producto, 'entrada', p['stock_inicial'], 'Stock inicial (carga de catálogo)', id_admin)

    cur.execute('DELETE FROM producto_atributos WHERE id_producto = %s', (id_producto,))
    if p['atributos']:
        cur.executemany('INSERT INTO producto_atributos (id_producto, id_atributo, valor) VALUES (%s, %s, %s)',
                        [(id_producto, atributos[n], v) for n, v in p['atributos'].items()])

    for pr in p['presentaciones']:
        cur.execute('SELECT id_presentacion FROM presentaciones WHERE id_producto = %s AND nombre = %s',
                    (id_producto, pr['nombre']))
        existente = cur.fetchone()
        if existente:
            id_pres = existente['id_presentacion']
            cur.execute('UPDATE presentaciones SET factor = %s, precio = %s, activo = 1 WHERE id_presentacion = %s',
                        (pr['factor'], pr['precio'], id_pres))
        else:
            cur.execute('INSERT INTO presentaciones (id_producto, nombre, factor, precio) VALUES (%s, %s, %s, %s)',
                        (id_producto, pr['nombre'], pr['factor'], pr['precio']))
            id_pres = cur.lastrowid
        if pr['es_predeterminada']:
            cur.execute('UPDATE presentaciones SET es_predeterminada = (id_presentacion = %s) WHERE id_producto = %s',
                        (id_pres, id_producto))
    return accion


def cargar_archivo(con, archivo: Path, simular: bool) -> None:
    datos = json.loads(archivo.read_text(encoding='utf-8'))
    cat = datos.get('categoria') or {}
    if not cat.get('slug') or not cat.get('nombre'):
        raise ErrorCatalogo('Falta "categoria" con "slug" y "nombre"')

    with con.cursor(pymysql.cursors.DictCursor) as cur:
        cur.execute('SELECT MIN(id_usuario) AS id FROM usuarios WHERE activo = 1')
        id_admin = cur.fetchone()['id']
        if not id_admin:
            raise ErrorCatalogo('No hay administrador. Ejecuta primero: python database/init_db.py')

        id_categoria, atributos = cargar_categoria(cur, cat)
        productos = [preparar_producto(p, datos.get('comunes', {}), set(atributos)) for p in datos.get('productos', [])]
        codigos = [p['codigo'] for p in productos]
        repetidos = {c for c in codigos if codigos.count(c) > 1}
        if repetidos:
            raise ErrorCatalogo(f'Códigos repetidos en el archivo: {sorted(repetidos)}')

        conteo = {'creado': 0, 'actualizado': 0}
        for p in productos:
            conteo[cargar_producto(cur, p, id_categoria, atributos, id_admin)] += 1
    print(f'  ✔ {conteo["creado"]} producto(s) creado(s), {conteo["actualizado"]} actualizado(s)')


def main() -> int:
    simular = '--simular' in sys.argv
    rutas = [Path(a) for a in sys.argv[1:] if not a.startswith('--')]
    rutas = [r if r.is_absolute() or r.exists() else CARPETA / r for r in rutas] or sorted((CARPETA / 'catalogo').glob('*.json'))
    if not rutas:
        print('No hay archivos .json en database/catalogo/')
        return 1

    import os
    try:
        con = conectar(os.environ.get('DB_NAME', 'ferreteria'))
    except pymysql.err.OperationalError as e:
        print(f'✘ No se pudo conectar a MySQL: {e.args[1] if len(e.args) > 1 else e}')
        print('  Revisa DB_HOST, DB_PORT, DB_USER, DB_PASSWORD y DB_NAME en backend/.env')
        return 1
    errores = 0
    try:
        for archivo in rutas:
            print(f'{archivo.name}')
            try:
                cargar_archivo(con, archivo, simular)
                con.rollback() if simular else con.commit()
            except (ErrorCatalogo, json.JSONDecodeError, KeyError) as e:
                con.rollback()
                errores += 1
                print(f'  ✘ No se cargó nada de este archivo: {e}')
    finally:
        con.close()
    if simular:
        print('\n(simulación: no se guardó ningún cambio)')
    return 1 if errores else 0


if __name__ == '__main__':
    sys.exit(main())
