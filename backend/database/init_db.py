"""Crea la base de datos, las tablas, los datos de ejemplo y el administrador inicial.

Uso (desde la carpeta backend/, con el entorno virtual activo):
    python database/init_db.py            # esquema + datos de ejemplo + admin
    python database/init_db.py --sin-datos  # solo esquema + admin

Es seguro ejecutarlo varias veces: no borra nada.
- Las tablas se crean con CREATE TABLE IF NOT EXISTS.
- Los datos de ejemplo solo se cargan si la tabla productos está vacía.
- El admin solo se crea si no existe ningún usuario.
"""
import os
import sys
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

CARPETA = Path(__file__).resolve().parent
load_dotenv(CARPETA.parent / '.env', override=True)


def leer_sentencias(archivo: Path) -> list[str]:
    """Sentencias del archivo, sin comentarios. Omite CREATE DATABASE y USE (están para Workbench):
    aquí la base de datos la decide DB_NAME, así las pruebas pueden usar ferreteria_test."""
    lineas = [l for l in archivo.read_text(encoding='utf-8').splitlines() if not l.strip().startswith('--')]
    sentencias = [s.strip() for s in '\n'.join(lineas).split(';') if s.strip()]
    return [s for s in sentencias if not s.upper().startswith(('CREATE DATABASE', 'USE '))]


def conectar(base_de_datos: str | None = None):
    return pymysql.connect(
        host=os.environ.get('DB_HOST', '127.0.0.1'),
        port=int(os.environ.get('DB_PORT', 3306)),
        user=os.environ.get('DB_USER', 'root'),
        password=os.environ.get('DB_PASSWORD', ''),
        database=base_de_datos,
        charset='utf8mb4',
    )


def inicializar(nombre_bd: str, con_datos: bool = True) -> None:
    if not nombre_bd.replace('_', '').isalnum():
        raise ValueError(f'Nombre de base de datos inválido: {nombre_bd!r}')

    con = conectar()
    with con.cursor() as cur:
        cur.execute(
            f'CREATE DATABASE IF NOT EXISTS `{nombre_bd}` '
            'CHARACTER SET utf8mb4 COLLATE utf8mb4_spanish_ci'
        )
    con.close()

    con = conectar(nombre_bd)
    try:
        with con.cursor() as cur:
            for sentencia in leer_sentencias(CARPETA / 'schema.sql'):
                cur.execute(sentencia)
            print(f'✔ Tablas listas en `{nombre_bd}`')

            if con_datos:
                cur.execute('SELECT COUNT(*) FROM productos')
                if cur.fetchone()[0] == 0:
                    for sentencia in leer_sentencias(CARPETA / 'seed.sql'):
                        cur.execute(sentencia)
                    print('✔ Datos de ejemplo cargados')
                else:
                    print('• Ya hay productos: no se cargan datos de ejemplo')

            cur.execute('SELECT COUNT(*) FROM usuarios')
            if cur.fetchone()[0] == 0:
                correo = os.environ.get('ADMIN_CORREO', 'admin@ferreteria.local')
                clave = os.environ.get('ADMIN_PASSWORD')
                if not clave or len(clave) < 8:
                    raise SystemExit('Define ADMIN_PASSWORD (mínimo 8 caracteres) en el .env')
                cur.execute(
                    'INSERT INTO usuarios (nombre, correo, password_hash) VALUES (%s, %s, %s)',
                    (os.environ.get('ADMIN_NOMBRE', 'Administrador'), correo, generate_password_hash(clave)),
                )
                print(f'✔ Administrador creado: {correo}')
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


if __name__ == '__main__':
    inicializar(os.environ.get('DB_NAME', 'ferreteria'), con_datos='--sin-datos' not in sys.argv)
