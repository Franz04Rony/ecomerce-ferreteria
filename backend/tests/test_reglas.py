"""Pruebas de reglas de negocio puras (no necesitan base de datos)."""
from decimal import Decimal

import pytest

from app.errores import ApiError
from app.services import pedidos, precios
from app.validacion import Validador


def test_precio_especial_tiene_prioridad():
    assert precios.precio_presentacion(Decimal('5.50'), Decimal('6'), Decimal('31.00')) == Decimal('31.00')


def test_precio_sin_especial_es_base_por_factor():
    assert precios.precio_presentacion(Decimal('5.50'), Decimal('6'), None) == Decimal('33.00')


def test_redondeo_a_centimos():
    assert precios.redondear(Decimal('2.345')) == Decimal('2.35')
    assert precios.precio_presentacion(Decimal('3.333'), Decimal('1'), None) == Decimal('3.33')


def test_cantidad_base_convierte_barras_a_metros():
    assert precios.cantidad_base(Decimal('3'), Decimal('6')) == Decimal('18.000')


@pytest.mark.parametrize('unidad, factor, esperado', [
    ('metro', 1, True), ('kg', 1, True), ('metro', 6, False), ('unidad', 1, False), ('plancha', 1, False),
])
def test_admite_decimales(unidad, factor, esperado):
    assert precios.admite_decimales(unidad, Decimal(factor)) is esperado


@pytest.mark.parametrize('actual, nuevo, permitido', [
    ('pendiente', 'confirmado', True),
    ('pendiente', 'entregado', False),
    ('confirmado', 'en_preparacion', True),
    ('despachado', 'cancelado', False),
    ('entregado', 'cancelado', False),
    ('cancelado', 'pendiente', False),
])
def test_transiciones(actual, nuevo, permitido):
    assert pedidos.transicion_permitida(actual, nuevo) is permitido


def test_codigo_aleatorio_sin_caracteres_confusos():
    codigos = {pedidos.generar_codigo('pedido') for _ in range(200)}
    assert len(codigos) > 190  # prácticamente sin repetidos
    for c in codigos:
        assert c.startswith('PED-') and len(c) == 10
        assert not set(c[4:]) & set('0O1IL')
    assert pedidos.generar_codigo('cotizacion').startswith('COT-')


def test_normalizar_codigo():
    assert pedidos.normalizar_codigo('  ped-7k3q9x ') == 'PED-7K3Q9X'


def cliente_valido(**cambios):
    datos = {'tipo_documento': 'DNI', 'numero_documento': '45678912', 'nombres': 'Juan', 'apellidos': 'Quispe',
             'telefono': '987654321', 'direccion': 'Av. Ferrocarril 123', 'distrito': 'Huancayo'}
    return {**datos, **cambios}


def test_cliente_dni_valido():
    assert pedidos.validar_cliente(cliente_valido())['numero_documento'] == '45678912'


@pytest.mark.parametrize('cambios, campo', [
    ({'numero_documento': '1234567'}, 'cliente.numero_documento'),
    ({'telefono': '12345'}, 'cliente.telefono'),
    ({'tipo_documento': 'RUC', 'numero_documento': '20123456789'}, 'cliente.razon_social'),
    ({'correo': 'no-es-correo'}, 'cliente.correo'),
    ({'direccion': ''}, 'cliente.direccion'),
])
def test_cliente_invalido(cambios, campo):
    with pytest.raises(ApiError) as e:
        pedidos.validar_cliente(cliente_valido(**cambios))
    assert e.value.status == 400
    assert campo in e.value.detalles


def test_cliente_ruc_no_exige_apellidos():
    c = pedidos.validar_cliente(cliente_valido(tipo_documento='RUC', numero_documento='20123456789',
                                               apellidos=None, razon_social='Metales del Centro SAC'))
    assert c['razon_social'] == 'Metales del Centro SAC'


def test_validador_decimal():
    v = Validador({'a': '2.555', 'b': 'abc', 'c': -1, 'd': '10.5'})
    v.decimal('a', decimales=2)
    v.decimal('b')
    v.decimal('c', minimo=0)
    assert v.decimal('d') == Decimal('10.5')
    assert set(v.errores) == {'a', 'b', 'c'}
