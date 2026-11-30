import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

CARPETA_BACKEND = Path(__file__).resolve().parent.parent
# override=True: el .env manda sobre variables heredadas (p. ej. del reinicio automático en modo debug),
# así un cambio en el .env siempre se aplica al reiniciar el servidor.
load_dotenv(CARPETA_BACKEND / '.env', override=True)


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')

    DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_NAME = os.environ.get('DB_NAME', 'ferreteria')

    UPLOAD_FOLDER = str(CARPETA_BACKEND / os.environ.get('UPLOAD_FOLDER', 'uploads'))
    FRONTEND_DIST = str((CARPETA_BACKEND.parent / 'frontend' / 'dist').resolve())
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB por request (fotos de productos)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
