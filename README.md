# Ferretería Metálica – E-commerce

Aplicativo web para la comercialización de productos de ferretería para construcciones metálicas (Huancayo).
Proyecto formativo CETPRO.

- **Frontend:** Astro 6 + TypeScript (sitio estático)
- **Backend:** Python 3.12 + Flask (API REST)
- **Base de datos:** MySQL

Documentación detallada en [`.claude/docs/`](.claude/docs/): [proyecto.md](.claude/docs/proyecto.md),
[backend.md](.claude/docs/backend.md) y [frontend.md](.claude/docs/frontend.md).

---

## Cómo ejecutarlo

**Backend** (en una terminal):

```powershell
cd backend
python -m venv .venv                 # solo la primera vez
.venv\Scripts\activate
pip install -r requirements.txt      # solo la primera vez
copy .env.example .env               # solo la primera vez; completar DB_PASSWORD
python database/init_db.py           # solo la primera vez: crea BD, tablas y admin
python database/cargar_catalogo.py   # carga los productos de database/catalogo/
python run.py                        # http://localhost:5000
```

**Frontend** (en otra terminal):

```powershell
cd frontend
npm install                          # solo la primera vez
npm run dev                          # http://localhost:4321 (con recarga automática)
npm run build                        # genera dist/, que Flask sirve en http://localhost:5000
```

- Tienda: http://localhost:5000 (o :4321 en desarrollo)
- Panel admin: http://localhost:5000/admin/ (usuario y contraseña: `ADMIN_CORREO` / `ADMIN_PASSWORD` del `.env`)

---

## La idea general

```
Navegador  ──►  frontend/ (Astro)  ──fetch /api/...──►  backend/ (Flask)  ──►  MySQL
               páginas y diseño                         reglas y datos         ferreteria
```

- El **frontend** solo muestra cosas y le pide datos al backend.
- El **backend** decide todo lo importante: precios, stock, estados y quién puede entrar al admin.
- Regla práctica: si cambias *cómo se ve*, tocas el frontend. Si cambias *cómo funciona el negocio*, tocas el backend.

---

## Backend (`backend/`)

```
backend/
├── run.py                 ← lo ejecutas para levantar el servidor
├── .env                   ← contraseñas y configuración (no se sube a git)
├── app/
│   ├── blueprints/        ← las RUTAS de la API (qué URL hace qué)
│   ├── services/          ← las REGLAS del negocio
│   └── (archivos sueltos) ← utilidades: conexión, errores, validación
├── database/              ← todo lo de la base de datos
└── tests/                 ← pruebas automáticas
```

### `app/blueprints/`: las rutas

Cada archivo agrupa las URLs de un tema. Reciben la petición, validan los datos y responden JSON.

| Archivo | URLs | Qué hace |
|---|---|---|
| `catalogo.py` | `/api/productos`, `/api/categorias` | Catálogo público: buscar, filtrar, ver ficha |
| `pedidos.py` | `/api/pedidos/...` | Validar carrito, crear pedido, consultar con código + DNI |
| `auth.py` | `/api/auth/...` | Login y logout del admin |
| `admin/*.py` | `/api/admin/...` | Una pestaña del panel por archivo (`productos.py`, `pedidos.py`, `inventario.py`…) |

Todo lo que está en `admin/` exige sesión de forma automática. Si agregas una ruta nueva ahí, queda protegida sin hacer nada extra.

### `app/services/`: las reglas del negocio

| Archivo | Reglas |
|---|---|
| `precios.py` | Precio de cada presentación (barra = metro × 6), redondeo, cuándo se permiten decimales |
| `stock.py` | Toda entrada, salida o ajuste de stock (deja registro en `movimientos_inventario`) |
| `pedidos.py` | Crear pedidos, estados permitidos (`TRANSICIONES`), descontar o devolver stock, descuentos, validar DNI/RUC/teléfono |
| `catalogo.py` | Búsqueda de productos y filtros por medidas |

### Archivos sueltos de `app/`

- `config.py`: lee el `.env`.
- `db.py`: conexión a MySQL.
- `errores.py`: formato de los errores (`{"error": "..."}`).
- `validacion.py`: revisa los datos que llegan.
- `auth_utils.py`: verificación del admin y límite de intentos.

### `database/`

| Archivo | Para qué |
|---|---|
| `schema.sql` | Definición de las tablas (también se puede ejecutar en MySQL Workbench) |
| `seed.sql` | Datos de ejemplo iniciales |
| `init_db.py` | Crea la BD, las tablas y el admin (`python database/init_db.py`) |
| `catalogo/*.json` | **Productos reales**, un archivo por familia (ángulos, barras…) |
| `cargar_catalogo.py` | Pasa esos JSON a la BD (`python database/cargar_catalogo.py`; `--simular` para probar sin guardar) |

---

## Frontend (`frontend/src/`)

```
src/
├── pages/       ← cada archivo = una página (el nombre es la URL)
├── layouts/     ← el "marco" que envuelve las páginas
├── components/  ← piezas reutilizables (header, footer…)
├── lib/         ← código TypeScript compartido (sin HTML)
└── styles/      ← CSS
```

### `pages/`: las páginas

El nombre del archivo es la URL: `catalogo.astro` es `/catalogo` y `admin/pedidos.astro` es `/admin/pedidos`.

**Tienda (cliente):**

| Página | Qué muestra |
|---|---|
| `index.astro` | Inicio: buscador, categorías, destacados, datos del negocio |
| `catalogo.astro` | Lista de productos con búsqueda, filtros por medida y orden |
| `producto.astro` | Ficha de un producto (`/producto?id=5`) y botón "Agregar" |
| `carrito.astro` | Carrito: cambiar cantidad o presentación, quitar |
| `checkout.astro` | Formulario de datos, confirmar pedido y pantalla con el código |
| `seguimiento.astro` | Consultar pedido con código + DNI |

**Panel admin (`pages/admin/`):**

| Página | Qué hace |
|---|---|
| `login.astro` | Iniciar sesión |
| `index.astro` | Dashboard: ventas, pendientes, alertas de stock |
| `productos.astro` / `producto.astro` | Lista de productos / formulario para crear o editar uno |
| `categorias.astro` | Categorías y sus medidas técnicas |
| `pedidos.astro` / `pedido.astro` | Lista de pedidos / detalle con botones de estado y descuento |
| `inventario.astro` | Registrar entradas, salidas y ajustes de stock |
| `clientes.astro`, `reportes.astro` | Clientes y reportes de ventas |

Cada página tiene arriba su **HTML**, en medio un `<script>` con la **lógica** (pide datos a la API y los pinta) y abajo su **`<style>`**.

### `layouts/` y `components/`

- `LayoutBase.astro`: marco de la tienda (header, footer, avisos).
- `LayoutAdmin.astro`: marco del panel (menú lateral; verifica la sesión antes de mostrar nada).
- `Header.astro`, `Footer.astro`, `Buscador.astro`, `Modal.astro`: piezas que se repiten.

### `lib/`: código compartido

| Archivo | Para qué |
|---|---|
| `api.ts` | **Única** forma de llamar al backend (`api.get`, `api.post`…) |
| `tipos.ts` | Forma de los datos que devuelve la API. Si el backend cambia un campo, se actualiza aquí y TypeScript marca dónde se usa |
| `negocio.ts` | **Nombre, WhatsApp, teléfono, dirección y horario** del negocio |
| `carrito.ts` | El carrito guardado en el navegador |
| `misPedidos.ts` | Datos del cliente y códigos de pedido recordados en el navegador |
| `plantillas.ts` | HTML que se repite: tarjeta de producto, badge de stock, línea de tiempo… |
| `formato.ts` | Formato de soles, fechas y unidades (`S/ 1,234.50`, `84 m`) |
| `estados.ts` | Nombres legibles de los estados del pedido |
| `formularios.ts`, `aviso.ts`, `modal.ts` | Errores en formularios, mensajes emergentes, ventanas de confirmación |
| `auth.ts`, `adminUi.ts` | Sesión del admin y utilidades del panel |

### `styles/`

- `global.css`: **colores**, tipografía y botones (variables `--color-primario`, etc.).
- `componentes.css`: tarjetas, tablas, badges, formularios.
- `admin.css`: diseño del panel.

---

## "Quiero cambiar…" → dónde ir

| Quiero… | Archivo |
|---|---|
| Poner el WhatsApp o la dirección reales | `frontend/src/lib/negocio.ts` |
| Cambiar los colores de la web | `frontend/src/styles/global.css` (bloque `:root`) |
| Cambiar textos o el diseño de una página | `frontend/src/pages/<página>.astro` |
| Cambiar cómo se ve la tarjeta de producto | `frontend/src/lib/plantillas.ts` |
| Agregar productos de un proveedor | Nuevo JSON en `backend/database/catalogo/` + `cargar_catalogo.py` |
| Agregar o editar un producto suelto | Panel admin → Productos |
| Cambiar qué estados de pedido se permiten | `backend/app/services/pedidos.py` (`TRANSICIONES`) |
| Cambiar la validación de DNI, RUC o teléfono | `backend/app/services/pedidos.py` (`validar_cliente`) + el formulario de `checkout.astro` |
| Cambiar cómo se calcula un precio | `backend/app/services/precios.py` |
| Agregar una columna a una tabla | `backend/database/schema.sql` + el service y blueprint que la usen + `frontend/src/lib/tipos.ts` |
| Cambiar la contraseña de la BD | `backend/.env` y reiniciar `python run.py` |

## Antes de dar por terminado un cambio

- **Si tocaste el backend:** `python -m pytest` en `backend/` (usa una BD aparte, `ferreteria_test`).
- **Si tocaste el frontend:** `npm run build` en `frontend/`, que también revisa los tipos.
