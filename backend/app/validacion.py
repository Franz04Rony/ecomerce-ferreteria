"""Validación de datos de entrada.

Uso:
    v = Validador(request.get_json(silent=True))
    nombre = v.texto('nombre', max_len=100)
    precio = v.decimal('precio_base', minimo=0)
    v.verificar()   # lanza ApiError 400 con todos los errores por campo
"""
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import request

from app.errores import ApiError

RE_CORREO = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


class Validador:
    def __init__(self, datos, prefijo: str = ''):
        if not isinstance(datos, dict):
            raise ApiError(400, 'Se esperaba un objeto JSON.')
        self.datos = datos
        self.prefijo = prefijo
        self.errores: dict[str, str] = {}

    def error(self, campo: str, mensaje: str) -> None:
        self.errores.setdefault(self.prefijo + campo, mensaje)

    def _valor(self, campo: str, requerido: bool):
        valor = self.datos.get(campo)
        if isinstance(valor, str):
            valor = valor.strip()
        if valor is None or valor == '':
            if requerido:
                self.error(campo, 'Este campo es obligatorio.')
            return None
        return valor

    def texto(self, campo, requerido=True, max_len=255, min_len=0, patron: re.Pattern | None = None,
              mensaje_patron='Formato inválido.') -> str | None:
        valor = self._valor(campo, requerido)
        if valor is None:
            return None
        if not isinstance(valor, str):
            valor = str(valor)
        if len(valor) < min_len:
            self.error(campo, f'Debe tener al menos {min_len} caracteres.')
        elif len(valor) > max_len:
            self.error(campo, f'Debe tener como máximo {max_len} caracteres.')
        elif patron and not patron.fullmatch(valor):
            self.error(campo, mensaje_patron)
        return valor

    def correo(self, campo, requerido=True) -> str | None:
        valor = self.texto(campo, requerido, max_len=120)
        if valor and not RE_CORREO.match(valor):
            self.error(campo, 'Correo inválido.')
        return valor.lower() if valor else valor

    def decimal(self, campo, requerido=True, minimo=None, maximo=None, decimales=2,
                mayor_que_cero=False) -> Decimal | None:
        valor = self._valor(campo, requerido)
        if valor is None:
            return None
        if isinstance(valor, bool):
            self.error(campo, 'Debe ser un número.')
            return None
        try:
            numero = Decimal(str(valor))
        except InvalidOperation:
            self.error(campo, 'Debe ser un número.')
            return None
        if not numero.is_finite():
            self.error(campo, 'Debe ser un número.')
            return None
        if -numero.as_tuple().exponent > decimales:
            self.error(campo, f'Máximo {decimales} decimales.')
        elif mayor_que_cero and numero <= 0:
            self.error(campo, 'Debe ser mayor que 0.')
        elif minimo is not None and numero < Decimal(str(minimo)):
            self.error(campo, f'Debe ser mayor o igual a {minimo}.')
        elif maximo is not None and numero > Decimal(str(maximo)):
            self.error(campo, f'Debe ser menor o igual a {maximo}.')
        return numero

    def entero(self, campo, requerido=True, minimo=None) -> int | None:
        valor = self._valor(campo, requerido)
        if valor is None:
            return None
        if isinstance(valor, bool) or not (isinstance(valor, int) or (isinstance(valor, str) and valor.isdigit())):
            self.error(campo, 'Debe ser un número entero.')
            return None
        numero = int(valor)
        if minimo is not None and numero < minimo:
            self.error(campo, f'Debe ser mayor o igual a {minimo}.')
        return numero

    def booleano(self, campo, por_defecto=False) -> bool:
        valor = self.datos.get(campo, por_defecto)
        if isinstance(valor, bool):
            return valor
        if valor in (0, 1, '0', '1'):
            return bool(int(valor))
        self.error(campo, 'Debe ser verdadero o falso.')
        return por_defecto

    def opcion(self, campo, opciones, requerido=True) -> str | None:
        valor = self._valor(campo, requerido)
        if valor is None:
            return None
        if valor not in opciones:
            self.error(campo, f'Valor no permitido. Opciones: {", ".join(opciones)}.')
            return None
        return valor

    def verificar(self) -> None:
        if self.errores:
            raise ApiError(400, 'Revisa los datos ingresados.', self.errores)


def json_requerido() -> dict:
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ApiError(400, 'Se esperaba un objeto JSON.')
    return datos


def paginacion(por_defecto: int = 12, maximo: int = 100) -> tuple[int, int, int]:
    """Lee ?pagina=&por_pagina= y devuelve (pagina, por_pagina, offset)."""
    try:
        pagina = max(1, int(request.args.get('pagina', 1)))
        por_pagina = min(maximo, max(1, int(request.args.get('por_pagina', por_defecto))))
    except ValueError:
        raise ApiError(400, 'Parámetros de paginación inválidos.')
    return pagina, por_pagina, (pagina - 1) * por_pagina


def rango_fechas() -> tuple[datetime | None, datetime | None]:
    """Lee ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD. `hasta` es inclusivo (devuelve el día siguiente a las 00:00)."""
    def leer(nombre):
        valor = request.args.get(nombre)
        if not valor:
            return None
        try:
            return datetime.combine(date.fromisoformat(valor), datetime.min.time())
        except ValueError:
            raise ApiError(400, f'Fecha inválida en "{nombre}". Usa el formato AAAA-MM-DD.')

    desde, hasta = leer('desde'), leer('hasta')
    return desde, (hasta + timedelta(days=1) if hasta else None)


def paginado(items: list, total: int, pagina: int, por_pagina: int) -> dict:
    return {'items': items, 'total': total, 'pagina': pagina, 'por_pagina': por_pagina}


def a_bool(filas, *campos):
    """Convierte columnas TINYINT(1) a True/False en una fila o lista de filas."""
    for fila in filas if isinstance(filas, list) else [filas]:
        if fila:
            for c in campos:
                if c in fila and fila[c] is not None:
                    fila[c] = bool(fila[c])
    return filas
