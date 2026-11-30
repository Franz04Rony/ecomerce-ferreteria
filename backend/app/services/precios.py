"""Cálculo de precios y conversión de unidades (backend.md §4, reglas 1 y 2)."""
from decimal import ROUND_HALF_UP, Decimal

CENTIMO = Decimal('0.01')
MILESIMA = Decimal('0.001')

# Unidades base que admiten cantidades con decimales (2.5 m, 0.750 kg)
UNIDADES_FRACCIONABLES = {'metro', 'kg'}

NOMBRE_UNIDAD = {
    'unidad': 'Unidad',
    'metro': 'Metro',
    'kg': 'Kilogramo',
    'plancha': 'Plancha',
    'caja': 'Caja',
}


def redondear(monto: Decimal) -> Decimal:
    return Decimal(monto).quantize(CENTIMO, rounding=ROUND_HALF_UP)


def precio_presentacion(precio_base: Decimal, factor: Decimal, precio_especial: Decimal | None) -> Decimal:
    """Precio de una presentación: el especial si existe; si no, precio_base × factor."""
    if precio_especial is not None:
        return redondear(precio_especial)
    return redondear(Decimal(precio_base) * Decimal(factor))


def cantidad_base(cantidad: Decimal, factor: Decimal) -> Decimal:
    """3 barras × 6 m = 18 m (lo que se descuenta del stock)."""
    return (Decimal(cantidad) * Decimal(factor)).quantize(MILESIMA, rounding=ROUND_HALF_UP)


def admite_decimales(unidad_base: str, factor: Decimal) -> bool:
    """Solo se vende fraccionado si la unidad base es metro/kg y la presentación es la unidad base (factor 1)."""
    return unidad_base in UNIDADES_FRACCIONABLES and Decimal(factor) == 1
