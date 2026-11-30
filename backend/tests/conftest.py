"""Las pruebas de integración usan una BD aparte (DB_NAME + '_test') que se BORRA y recrea en cada ejecución.
Nunca tocan la base de datos de desarrollo. Si MySQL no está disponible, se saltan."""
import os
import sys
from pathlib import Path

import pymysql
import pytest

CARPETA_BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARPETA_BACKEND))
sys.path.insert(0, str(CARPETA_BACKEND / 'database'))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402

BD_PRUEBAS = f'{Config.DB_NAME}_test'
ADMIN = {'correo': 'admin@test.local', 'password': 'clave-de-prueba'}


def _conexion_disponible() -> str | None:
    try:
        pymysql.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
                        password=Config.DB_PASSWORD, connect_timeout=3).close()
        return None
    except pymysql.err.MySQLError as e:
        return str(e)


@pytest.fixture(scope='session')
def bd_pruebas():
    error = _conexion_disponible()
    if error:
        pytest.skip(f'MySQL no disponible: {error}')

    import init_db
    assert BD_PRUEBAS.endswith('_test')
    con = pymysql.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER, password=Config.DB_PASSWORD)
    with con.cursor() as cur:
        cur.execute(f'DROP DATABASE IF EXISTS `{BD_PRUEBAS}`')
    con.close()

    os.environ['ADMIN_CORREO'] = ADMIN['correo']
    os.environ['ADMIN_PASSWORD'] = ADMIN['password']
    init_db.inicializar(BD_PRUEBAS, con_datos=True)
    return BD_PRUEBAS


@pytest.fixture()
def app(bd_pruebas):
    return create_app({'DB_NAME': bd_pruebas, 'TESTING': True})


@pytest.fixture()
def cliente(app):
    return app.test_client()


@pytest.fixture()
def admin(app):
    c = app.test_client()
    r = c.post('/api/auth/login', json=ADMIN)
    assert r.status_code == 200, r.json
    return c
