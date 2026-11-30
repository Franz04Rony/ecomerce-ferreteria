from pathlib import Path

from flask import Flask, abort, send_from_directory

from app.config import Config
from app.db import close_db
from app.errores import ProveedorJSON, registrar_manejadores


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if config:
        app.config.update(config)

    if not app.config.get('SECRET_KEY'):
        raise RuntimeError('Falta SECRET_KEY en el archivo .env')

    app.json = ProveedorJSON(app)
    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)

    app.teardown_appcontext(close_db)
    registrar_manejadores(app)

    from app.blueprints.admin import bp as admin_bp
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.catalogo import bp as catalogo_bp
    from app.blueprints.pedidos import bp as pedidos_bp

    app.register_blueprint(catalogo_bp)
    app.register_blueprint(pedidos_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    registrar_estaticos(app)
    return app


def registrar_estaticos(app: Flask) -> None:
    """Sirve las fotos subidas y el frontend compilado por Astro (frontend/dist)."""

    @app.get('/uploads/<path:archivo>')
    def uploads(archivo):
        return send_from_directory(app.config['UPLOAD_FOLDER'], archivo, max_age=60 * 60 * 24)

    @app.get('/', defaults={'ruta': ''})
    @app.get('/<path:ruta>')
    def frontend(ruta: str):
        if ruta.startswith('api/'):
            abort(404)
        dist = Path(app.config['FRONTEND_DIST'])
        if not dist.is_dir():
            return (
                '<h1>Frontend sin compilar</h1><p>Ejecuta <code>npm run build</code> en la carpeta '
                '<code>frontend/</code>, o usa <code>npm run dev</code> (http://localhost:4321) durante el desarrollo.</p>',
                503,
            )
        # /catalogo → catalogo/index.html (formato de carpetas de Astro); /_astro/x.css → archivo tal cual
        for candidato in (ruta, f'{ruta}/index.html'.lstrip('/')):
            if candidato and (dist / candidato).is_file():
                return send_from_directory(dist, candidato)
        if (dist / '404.html').is_file():
            return send_from_directory(dist, '404.html'), 404
        abort(404)
