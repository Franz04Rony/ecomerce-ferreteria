"""Pruebas de los archivos de database/catalogo/ y del cargador."""
import json
from pathlib import Path

import pytest

from cargar_catalogo import ErrorCatalogo, cargar_archivo, preparar_producto

CATALOGO = Path(__file__).resolve().parent.parent / 'database' / 'catalogo'
ARCHIVOS = sorted(CATALOGO.glob('*.json'))


@pytest.mark.parametrize('archivo', ARCHIVOS, ids=[a.name for a in ARCHIVOS])
def test_archivos_de_catalogo_son_validos(archivo):
    """Sin BD: cada producto pasa las validaciones del cargador."""
    datos = json.loads(archivo.read_text(encoding='utf-8'))
    nombres_atributos = {a['nombre'] for a in datos['categoria'].get('atributos', [])}
    productos = [preparar_producto(p, datos.get('comunes', {}), nombres_atributos) for p in datos['productos']]
    codigos = [p['codigo'] for p in productos]
    assert len(codigos) == len(set(codigos)), 'códigos repetidos'


def test_angulos_dual_tiene_las_19_medidas():
    datos = json.loads((CATALOGO / 'angulos-calidad-dual.json').read_text(encoding='utf-8'))
    assert len(datos['productos']) == 19


def test_atributo_desconocido_es_rechazado():
    with pytest.raises(ErrorCatalogo):
        preparar_producto({'codigo': 'X', 'nombre': 'X', 'unidad_base': 'metro', 'precio_base': 1,
                           'atributos': {'Color': 1}}, {}, {'Alas'})


def test_carga_es_idempotente(app, bd_pruebas):
    """Con BD: cargar dos veces el mismo archivo no duplica productos ni suma stock."""
    import pymysql.cursors
    from init_db import conectar

    archivo = CATALOGO / 'angulos-calidad-dual.json'
    con = conectar(bd_pruebas)
    try:
        cargar_archivo(con, archivo, simular=False)
        con.commit()
        cargar_archivo(con, archivo, simular=False)
        con.commit()
        with con.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute("SELECT COUNT(*) AS n, SUM(stock) AS stock FROM productos WHERE codigo LIKE 'ANGD-%%'")
            fila = cur.fetchone()
            cur.execute("SELECT COUNT(*) AS n FROM presentaciones pr JOIN productos p USING (id_producto) "
                        "WHERE p.codigo = 'ANGD-2-18'")
            presentaciones = cur.fetchone()['n']
    finally:
        con.close()
    assert fila['n'] == 19
    assert presentaciones == 2
    assert fila['stock'] > 0

    r = app.test_client().get('/api/productos?categoria=angulos&attr_9_min=6&q=A572')  # Espesor >= 6 mm
    assert r.status_code == 200
    assert all('A572' in p['nombre'] for p in r.json['items']) and r.json['total'] == 13  # 1/4", 5/16", 3/8" y 1/2"
