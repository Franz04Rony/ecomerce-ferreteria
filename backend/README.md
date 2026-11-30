# Backend – API Flask + MySQL

Documentación completa (esquema, endpoints, reglas de negocio): `../.claude/docs/backend.md`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # completar credenciales de MySQL
python database/init_db.py      # BD + tablas + datos de ejemplo + admin inicial
python run.py                   # http://localhost:5000
python -m pytest                # pruebas (BD aparte: <DB_NAME>_test, se recrea en cada ejecución)
```

Admin inicial: el de `ADMIN_CORREO` / `ADMIN_PASSWORD` del `.env`.
