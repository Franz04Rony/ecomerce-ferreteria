"""Catálogo público: /api/categorias y /api/productos"""
from flask import Blueprint, request

from app.db import get_db, query_all
from app.services.catalogo import buscar_productos, obtener_producto, url_imagen
from app.validacion import a_bool, paginacion, paginado

bp = Blueprint('catalogo', __name__, url_prefix='/api')


@bp.get('/categorias')
def listar_categorias():
    categorias = query_all(
        '''SELECT c.id_categoria, c.nombre, c.slug, c.descripcion, c.imagen,
                  (SELECT COUNT(*) FROM productos p WHERE p.id_categoria = c.id_categoria AND p.activo = 1) AS total_productos
           FROM categorias c WHERE c.activo = 1 ORDER BY c.nombre'''
    )
    atributos = query_all(
        '''SELECT a.id_atributo, a.id_categoria, a.nombre, a.unidad, a.filtrable,
                  MIN(pa.valor) AS valor_min, MAX(pa.valor) AS valor_max
           FROM atributos a
           LEFT JOIN producto_atributos pa ON pa.id_atributo = a.id_atributo
           GROUP BY a.id_atributo, a.id_categoria, a.nombre, a.unidad, a.filtrable, a.orden
           ORDER BY a.orden, a.nombre'''
    )
    a_bool(atributos, 'filtrable')
    for c in categorias:
        c['imagen'] = url_imagen(c['imagen'])
        c['atributos'] = [a for a in atributos if a['id_categoria'] == c['id_categoria']]
    return {'items': categorias}


@bp.get('/productos')
def listar_productos():
    pagina, por_pagina, offset = paginacion(por_defecto=12)
    with get_db().cursor() as cur:
        items, total = buscar_productos(cur, request.args, pagina, por_pagina, offset, solo_activos=True)
    for p in items:
        p.pop('activo', None)
    return paginado(items, total, pagina, por_pagina)


@bp.get('/productos/<int:id_producto>')
def ver_producto(id_producto: int):
    with get_db().cursor() as cur:
        return obtener_producto(cur, id_producto, solo_activos=True)
