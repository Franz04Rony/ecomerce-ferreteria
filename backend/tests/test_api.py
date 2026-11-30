"""Pruebas de integración de la API contra MySQL (BD de pruebas con los datos de seed.sql).

Datos de seed usados:
- Producto 1 "Tubo cuadrado": stock 240 m, presentación 1 = Barra de 6 m (S/ 31.00), presentación 2 = Metro (S/ 5.50)
- Producto 7 "Plancha galvanizada": stock 0, presentación 12
"""
import pytest

CLIENTE = {'tipo_documento': 'DNI', 'numero_documento': '45678912', 'nombres': 'Juan', 'apellidos': 'Quispe',
           'telefono': '987654321', 'direccion': 'Jr. Ancash 456', 'distrito': 'El Tambo'}


def crear_pedido(cliente, items, tipo='pedido', datos_cliente=None):
    return cliente.post('/api/pedidos', json={'tipo': tipo, 'cliente': datos_cliente or CLIENTE, 'items': items})


def stock_producto(admin, id_producto):
    return admin.get(f'/api/admin/productos/{id_producto}').json['stock']


# ---------------------------------------------------------------- catálogo

def test_categorias_con_atributos(cliente):
    r = cliente.get('/api/categorias')
    assert r.status_code == 200
    perfiles = next(c for c in r.json['items'] if c['slug'] == 'perfiles-cuadrados')
    assert {a['nombre'] for a in perfiles['atributos']} == {'Ancho', 'Alto', 'Espesor', 'Longitud'}


def test_listar_y_buscar_productos(cliente):
    r = cliente.get('/api/productos?q=tubo')
    assert r.status_code == 200
    assert r.json['total'] == 3
    tubo = next(p for p in r.json['items'] if p['codigo'] == 'TC-25-15')
    assert tubo['precio_desde'] == 31.0 and tubo['presentacion_desde'] == 'Barra de 6 m'


def test_filtro_por_categoria_y_medida(cliente):
    r = cliente.get('/api/productos?categoria=perfiles-cuadrados&attr_1_min=30')
    assert [p['codigo'] for p in r.json['items']] == ['TR-40-20-15']


def test_ficha_de_producto(cliente):
    r = cliente.get('/api/productos/1')
    assert r.status_code == 200
    assert {p['nombre']: p['precio'] for p in r.json['presentaciones']} == {'Barra de 6 m': 31.0, 'Metro': 5.5}
    assert len(r.json['atributos']) == 4


def test_producto_inexistente(cliente):
    r = cliente.get('/api/productos/9999')
    assert r.status_code == 404 and 'error' in r.json


# ---------------------------------------------------------------- carrito y pedidos

def test_validar_carrito_recalcula_precios(cliente):
    r = cliente.post('/api/pedidos/validar', json={'items': [
        {'id_presentacion': 1, 'cantidad': 2},      # 2 barras × 31.00
        {'id_presentacion': 2, 'cantidad': 2.5},    # 2.5 m × 5.50
    ]})
    assert r.status_code == 200, r.json
    assert r.json['subtotal'] == 62.0 + 13.75
    assert r.json['avisos_stock'] == []


def test_barras_no_admiten_decimales(cliente):
    r = cliente.post('/api/pedidos/validar', json={'items': [{'id_presentacion': 1, 'cantidad': 1.5}]})
    assert r.status_code == 400


def test_pedido_sin_stock_da_409_pero_cotizacion_si_se_permite(cliente):
    assert crear_pedido(cliente, [{'id_presentacion': 12, 'cantidad': 1}]).status_code == 409
    r = crear_pedido(cliente, [{'id_presentacion': 12, 'cantidad': 1}], tipo='cotizacion')
    assert r.status_code == 201 and r.json['codigo'].startswith('COT-')


def test_flujo_completo_pedido(cliente, admin):
    stock_inicial = stock_producto(admin, 1)

    r = crear_pedido(cliente, [{'id_presentacion': 1, 'cantidad': 3}])  # 3 barras = 18 m
    assert r.status_code == 201, r.json
    codigo, id_pedido = r.json['codigo'], r.json['id_pedido']
    assert r.json['total'] == 93.0

    # Crear el pedido NO descuenta stock
    assert stock_producto(admin, 1) == stock_inicial

    # Consulta pública: código + documento
    r = cliente.post('/api/pedidos/consulta', json={'codigo': codigo.lower(), 'numero_documento': '45678912'})
    assert r.status_code == 200 and r.json['estado'] == 'pendiente'
    assert cliente.post('/api/pedidos/consulta', json={'codigo': codigo, 'numero_documento': '11111111'}).status_code == 404

    # Transición inválida
    r = admin.patch(f'/api/admin/pedidos/{id_pedido}/estado', json={'estado': 'entregado'})
    assert r.status_code == 409

    # Confirmar descuenta 18 m
    r = admin.patch(f'/api/admin/pedidos/{id_pedido}/estado', json={'estado': 'confirmado'})
    assert r.status_code == 200, r.json
    assert stock_producto(admin, 1) == stock_inicial - 18

    # Descuento
    r = admin.patch(f'/api/admin/pedidos/{id_pedido}/descuento', json={'descuento': 3})
    assert r.json['total'] == 90.0

    # Cancelar devuelve el stock
    assert admin.patch(f'/api/admin/pedidos/{id_pedido}/estado', json={'estado': 'cancelado'}).status_code == 200
    assert stock_producto(admin, 1) == stock_inicial

    # El cliente ve el historial completo
    r = cliente.post('/api/pedidos/consulta', json={'codigo': codigo, 'numero_documento': '45678912'})
    assert [e['estado'] for e in r.json['historial']] == ['pendiente', 'confirmado', 'cancelado']
    assert 'usuario' not in r.json['historial'][1]


def test_mismo_documento_no_duplica_cliente(cliente, admin):
    crear_pedido(cliente, [{'id_presentacion': 19, 'cantidad': 1}], datos_cliente={**CLIENTE, 'numero_documento': '70000001'})
    crear_pedido(cliente, [{'id_presentacion': 19, 'cantidad': 2}],
                 datos_cliente={**CLIENTE, 'numero_documento': '70000001', 'telefono': '912345678'})
    r = admin.get('/api/admin/clientes?q=70000001')
    assert r.json['total'] == 1
    assert r.json['items'][0]['telefono'] == '912345678'
    assert r.json['items'][0]['total_pedidos'] == 2


def test_datos_invalidos_devuelven_detalles(cliente):
    r = crear_pedido(cliente, [{'id_presentacion': 1, 'cantidad': 1}], datos_cliente={**CLIENTE, 'numero_documento': '123'})
    assert r.status_code == 400
    assert 'cliente.numero_documento' in r.json['detalles']


# ---------------------------------------------------------------- admin

@pytest.mark.parametrize('metodo, ruta', [
    ('get', '/api/admin/dashboard'),
    ('get', '/api/admin/pedidos'),
    ('post', '/api/admin/productos'),
    ('get', '/api/auth/yo'),
])
def test_admin_sin_sesion_da_401(cliente, metodo, ruta):
    assert getattr(cliente, metodo)(ruta).status_code == 401


def test_login_incorrecto(cliente):
    r = cliente.post('/api/auth/login', json={'correo': 'admin@test.local', 'password': 'mala-clave'})
    assert r.status_code == 401


def test_crear_producto_con_stock_inicial(admin):
    r = admin.post('/api/admin/productos', json={
        'codigo': 'tc-30-20', 'nombre': 'Tubo cuadrado 30 x 30 x 2 mm', 'id_categoria': 1,
        'unidad_base': 'metro', 'precio_base': 7.2, 'stock_inicial': 60, 'stock_minimo': 12,
        'atributos': {'1': 30, '2': 30, '3': 2, '4': 6},
    })
    assert r.status_code == 201, r.json
    assert r.json['codigo'] == 'TC-30-20' and r.json['stock'] == 60
    assert [p['nombre'] for p in r.json['presentaciones']] == ['Metro']

    movs = admin.get(f'/api/admin/inventario/movimientos?id_producto={r.json["id_producto"]}').json
    assert movs['items'][0]['motivo'] == 'Stock inicial'

    # Código repetido
    r2 = admin.post('/api/admin/productos', json={'codigo': 'TC-30-20', 'nombre': 'Otro', 'id_categoria': 1,
                                                  'unidad_base': 'metro', 'precio_base': 1})
    assert r2.status_code == 409


def test_atributo_de_otra_categoria_es_rechazado(admin):
    r = admin.post('/api/admin/productos', json={
        'codigo': 'X-1', 'nombre': 'Producto X', 'id_categoria': 1, 'unidad_base': 'unidad', 'precio_base': 1,
        'atributos': {'14': 100},  # 14 = Largo de Planchas
    })
    assert r.status_code == 400


def test_ajuste_de_inventario(admin):
    r = admin.post('/api/admin/inventario/movimientos',
                   json={'id_producto': 4, 'tipo': 'ajuste', 'cantidad': 295.5, 'motivo': 'Inventario físico'})
    assert r.status_code == 201 and r.json['stock_resultante'] == 295.5
    r = admin.post('/api/admin/inventario/movimientos',
                   json={'id_producto': 4, 'tipo': 'salida', 'cantidad': 10000, 'motivo': 'Merma'})
    assert r.status_code == 409


def test_dashboard_y_reportes(admin):
    r = admin.get('/api/admin/dashboard')
    assert r.status_code == 200
    assert any(a['codigo'] == 'PLT-1-18' for a in r.json['alertas_stock'])  # stock 6 < mínimo 30
    assert admin.get('/api/admin/reportes/ventas?agrupar=mes').status_code == 200
    assert admin.get('/api/admin/reportes/top-productos').status_code == 200
