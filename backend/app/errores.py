"""Errores de la API con formato uniforme: { "error": "...", "detalles": ... }"""
from datetime import date, datetime
from decimal import Decimal

import pymysql
from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, mensaje: str, detalles=None):
        super().__init__(mensaje)
        self.status = status
        self.mensaje = mensaje
        self.detalles = detalles


class ProveedorJSON(DefaultJSONProvider):
    """Decimal → número y fechas → ISO 8601 (Flask por defecto los convierte a texto)."""

    ensure_ascii = False
    sort_keys = False

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        return DefaultJSONProvider.default(o)


MENSAJES_HTTP = {
    400: 'Solicitud inválida.',
    401: 'Debes iniciar sesión.',
    403: 'No tienes permiso.',
    404: 'Recurso no encontrado.',
    405: 'Método no permitido.',
    413: 'El archivo es demasiado grande (máximo 2 MB).',
    429: 'Demasiados intentos. Espera un momento.',
}


def _respuesta(status: int, mensaje: str, detalles=None):
    cuerpo = {'error': mensaje}
    if detalles is not None:
        cuerpo['detalles'] = detalles
    return jsonify(cuerpo), status


def registrar_manejadores(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def _api_error(e: ApiError):
        return _respuesta(e.status, e.mensaje, e.detalles)

    @app.errorhandler(HTTPException)
    def _http_error(e: HTTPException):
        if request.path.startswith('/api/'):
            return _respuesta(e.code or 500, MENSAJES_HTTP.get(e.code or 500, e.description))
        return e

    @app.errorhandler(pymysql.err.OperationalError)
    def _error_bd(e: pymysql.err.OperationalError):
        codigo = e.args[0] if e.args else None
        if codigo in (1045, 1049, 2003):  # acceso denegado, BD inexistente, servidor apagado
            app.logger.error('No se pudo conectar a MySQL (%s): %s', codigo, e)
            return _respuesta(503, 'El servicio no está disponible en este momento (base de datos sin conexión).')
        app.logger.exception('Error de base de datos: %s', e)
        return _respuesta(500, 'Ocurrió un error interno. Inténtalo de nuevo.')

    @app.errorhandler(Exception)
    def _error_inesperado(e: Exception):
        app.logger.exception('Error no controlado: %s', e)
        return _respuesta(500, 'Ocurrió un error interno. Inténtalo de nuevo.')
