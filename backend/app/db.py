"""Conexión a MySQL: una conexión por request, guardada en flask.g.

Reglas:
- SIEMPRE consultas parametrizadas: cur.execute(sql, (valor,)), nunca f-strings con datos del usuario.
- Cuando se pasan parámetros, un % literal en el SQL se escribe %% (p. ej. DATE_FORMAT(fecha, '%%Y-%%m')).
- Las escrituras van dentro de `with transaccion() as cur:` (commit al salir, rollback si hay error).
"""
from contextlib import contextmanager

import pymysql
import pymysql.cursors
from flask import current_app, g


def get_db() -> pymysql.connections.Connection:
    if 'db' not in g:
        c = current_app.config
        g.db = pymysql.connect(
            host=c['DB_HOST'],
            port=c['DB_PORT'],
            user=c['DB_USER'],
            password=c['DB_PASSWORD'],
            database=c['DB_NAME'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
    return g.db


def close_db(_error=None) -> None:
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query_all(sql: str, params: tuple | list | None = None) -> list[dict]:
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return list(cur.fetchall())


def query_one(sql: str, params: tuple | list | None = None) -> dict | None:
    with get_db().cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


@contextmanager
def transaccion():
    conn = get_db()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
