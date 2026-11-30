# Backend – API Flask + MySQL

> Contexto general en [proyecto.md](proyecto.md). Contrato con el frontend en §6 (API).

## 1. Tecnologías

| Paquete | Uso |
|---|---|
| Python 3.12 | Lenguaje |
| Flask 3 | Framework web, blueprints |
| PyMySQL + cryptography | Conector a MySQL (consultas SQL parametrizadas); cryptography es necesario para la autenticación de MySQL 8 |
| python-dotenv | Leer configuración desde `.env` |
| Werkzeug (incluido en Flask) | `generate_password_hash` / `check_password_hash` |
| pytest | Pruebas |

Se usa **SQL escrito a mano con PyMySQL** (no ORM) para que el esquema se administre igual que en
phpMyAdmin/XAMPP y el código sea fácil de explicar en la sustentación.

## 2. Estructura de carpetas

```
backend/
├── app/
│   ├── __init__.py          create_app(): config, blueprints, sirve frontend/dist/ (/x → x/index.html, 404 → 404.html), errores
│   ├── config.py            Lee .env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, SECRET_KEY, UPLOAD_FOLDER)
│   ├── db.py                get_db() / close_db() por request, helpers query_one / query_all / execute
│   ├── auth_utils.py        cargar_admin(), @admin_required, @limitar (intentos por IP)
│   ├── errores.py           ApiError, formato JSON de errores, Decimal→número, 503 si MySQL no conecta
│   ├── validacion.py        Validador (errores por campo), paginación, rango de fechas
│   ├── blueprints/
│   │   ├── auth.py          /api/auth/... (login del administrador)
│   │   ├── catalogo.py      /api/categorias, /api/productos (público)
│   │   ├── pedidos.py       /api/pedidos (público: crear y consultar sin cuenta)
│   │   └── admin/           /api/admin/... (productos, categorias, pedidos, inventario, clientes, reportes)
│   └── services/            lógica de negocio sin HTTP: precios.py, stock.py, pedidos.py, catalogo.py
├── database/
│   ├── schema.sql           CREATE TABLE IF NOT EXISTS ... (fuente de verdad del esquema)
│   ├── seed.sql             categorías, atributos, 11 productos de ejemplo con presentaciones
│   ├── init_db.py           crea BD + tablas + datos de ejemplo + admin (no borra nada)
│   ├── cargar_catalogo.py   carga/actualiza productos reales desde catalogo/*.json (upsert por código)
│   └── catalogo/            un JSON por familia de productos (fichas del proveedor)
├── uploads/                 fotos de productos (no se versiona)
├── tests/
├── .env.example             plantilla de configuración (sin contraseñas reales)
├── requirements.txt
└── run.py                   punto de entrada: python run.py
```

Regla: **los blueprints validan la entrada y responden JSON; la lógica (precios, stock, transiciones de estado)
vive en `services/`** para poder probarla sin levantar el servidor.

## 3. Base de datos

### 3.1 Convenciones

- Motor `InnoDB`, charset `utf8mb4`, collation `utf8mb4_spanish_ci` (búsquedas sin distinguir mayúsculas ni tildes).
- Nombres de tablas y columnas en `snake_case`, en español, tablas en plural.
- PK: `id_<singular>` `INT UNSIGNED AUTO_INCREMENT`.
- Dinero: `DECIMAL(10,2)`. Cantidades y medidas: `DECIMAL(10,3)` (permite 2.5 m, 0.750 kg). **Nunca `FLOAT`.**
- Toda tabla principal tiene `creado_en DATETIME DEFAULT CURRENT_TIMESTAMP`.
- Borrado lógico (`activo TINYINT(1)`) en productos, categorías y usuarios: no se borran filas que ya tienen pedidos.

### 3.2 Tablas

Se amplía el diseño preliminar del plan para cubrir: unidades de venta, fichas técnicas, filtros por medidas,
DNI/RUC, historial de estados, movimientos de inventario y cotizaciones.

**usuarios** — solo administradores (los clientes no tienen cuenta)

| Campo | Tipo | Notas |
|---|---|---|
| id_usuario | INT PK | |
| nombre | VARCHAR(100) | |
| correo | VARCHAR(120) UNIQUE | login |
| password_hash | VARCHAR(255) | **nunca la contraseña en texto plano** |
| activo | TINYINT(1) DEFAULT 1 | |

El primer administrador se crea con `seed.sql` (o un script `crear_admin.py`). No hay pantalla de alta de usuarios.

**clientes** — se crea o actualiza automáticamente al registrar un pedido (sin cuenta ni contraseña)

| Campo | Tipo | Notas |
|---|---|---|
| id_cliente | INT PK | |
| tipo_documento | ENUM('DNI','RUC','CE') | |
| numero_documento | VARCHAR(11) UNIQUE | DNI 8 dígitos, RUC 11. **Identifica al cliente** |
| nombres, apellidos | VARCHAR(100) | |
| razon_social | VARCHAR(150) NULL | solo si es RUC |
| telefono | VARCHAR(15) | |
| correo | VARCHAR(120) | |
| direccion | VARCHAR(200) | dirección de entrega por defecto |
| distrito | VARCHAR(60) | p. ej. Huancayo, El Tambo, Chilca |

**categorias**

| Campo | Tipo | Notas |
|---|---|---|
| id_categoria | INT PK | |
| nombre | VARCHAR(80) UNIQUE | "Perfiles cuadrados", "Planchas", "Electrodos"… |
| slug | VARCHAR(80) UNIQUE | para URLs: `perfiles-cuadrados` |
| descripcion | TEXT | |
| imagen | VARCHAR(255) NULL | |
| activo | TINYINT(1) | |

**atributos** — medidas técnicas que aplican a cada categoría (definen los filtros)

| Campo | Tipo | Notas |
|---|---|---|
| id_atributo | INT PK | |
| id_categoria | INT FK | |
| nombre | VARCHAR(50) | "Ancho", "Espesor", "Diámetro" |
| unidad | VARCHAR(10) | "mm", "m", "kg/m", "pulg" |
| filtrable | TINYINT(1) | si aparece como filtro en el catálogo |
| orden | TINYINT | orden de visualización |

Atributos iniciales (seed), tomados del plan:

| Categoría | Atributos |
|---|---|
| Perfiles cuadrados | Ancho, alto, espesor, longitud |
| Perfiles redondos | Diámetro, espesor, longitud |
| Ángulos | Alas, espesor, longitud |
| Platinas | Ancho, espesor, longitud |
| Planchas | Largo, ancho, espesor |
| Canales U | Altura, alas, espesor |
| Vigas H | Altura, ancho, peso |

**productos**

| Campo | Tipo | Notas |
|---|---|---|
| id_producto | INT PK | |
| codigo | VARCHAR(30) UNIQUE | código interno / SKU, se puede buscar |
| nombre | VARCHAR(150) | "Tubo cuadrado 1\" x 1\" x 1.5 mm x 6 m" |
| descripcion | TEXT | |
| id_categoria | INT FK | |
| marca | VARCHAR(60) NULL | |
| material | VARCHAR(60) NULL | "Acero LAC", "Galvanizado" |
| norma | VARCHAR(60) NULL | "ASTM A500", "NTP 341.031" |
| unidad_base | ENUM('unidad','metro','kg','plancha','caja') | unidad en la que se guarda el stock |
| precio_base | DECIMAL(10,2) | precio por **unidad base** |
| stock | DECIMAL(10,3) | en unidad base |
| stock_minimo | DECIMAL(10,3) DEFAULT 0 | genera alerta cuando `stock <= stock_minimo` |
| peso_kg | DECIMAL(10,3) NULL | peso por unidad base (logística) |
| imagen | VARCHAR(255) NULL | ruta relativa en `uploads/` |
| destacado | TINYINT(1) | aparece en la página principal |
| activo | TINYINT(1) | |

**producto_atributos** — valores de la ficha técnica de cada producto

| Campo | Tipo | Notas |
|---|---|---|
| id_producto | INT FK | PK compuesta (id_producto, id_atributo) |
| id_atributo | INT FK | |
| valor | DECIMAL(10,3) | numérico para poder filtrar por rango |

**presentaciones** — unidades de venta (resuelve "barra completa o por metro")

| Campo | Tipo | Notas |
|---|---|---|
| id_presentacion | INT PK | |
| id_producto | INT FK | |
| nombre | VARCHAR(40) | "Barra de 6 m", "Metro", "Caja x 20 kg" |
| factor | DECIMAL(10,3) | cuántas unidades base equivale: barra 6 m → 6.000 |
| precio | DECIMAL(10,2) NULL | NULL = `precio_base × factor`; con valor = precio especial |
| es_predeterminada | TINYINT(1) | la que aparece seleccionada en el carrito |
| activo | TINYINT(1) | |

Todo producto tiene **al menos una** presentación (la de factor 1).

**pedidos** — pedidos y cotizaciones comparten tabla

| Campo | Tipo | Notas |
|---|---|---|
| id_pedido | INT PK | |
| codigo | VARCHAR(12) UNIQUE | aleatorio, no correlativo: `PED-7K3Q9X`, `COT-M4T8PA` (ver §4.1) |
| tipo | ENUM('pedido','cotizacion') | |
| id_cliente | INT FK | |
| fecha | DATETIME | |
| estado | ENUM(ver §5) | |
| subtotal | DECIMAL(10,2) | |
| descuento | DECIMAL(10,2) DEFAULT 0 | solo lo aplica el administrador |
| total | DECIMAL(10,2) | `subtotal - descuento` |
| nombre_contacto | VARCHAR(200) | copia al momento del pedido |
| telefono_contacto | VARCHAR(15) | copia al momento del pedido |
| direccion_entrega | VARCHAR(200) | copia al momento del pedido |
| observaciones | TEXT NULL | |

**detalle_pedido**

| Campo | Tipo | Notas |
|---|---|---|
| id_detalle | INT PK | |
| id_pedido | INT FK | |
| id_producto | INT FK | |
| id_presentacion | INT FK | |
| descripcion | VARCHAR(200) | copia del nombre + presentación (congelado) |
| cantidad | DECIMAL(10,3) | en la presentación elegida (p. ej. 3 barras) |
| factor | DECIMAL(10,3) | copia del factor al momento de la venta |
| cantidad_base | DECIMAL(10,3) | `cantidad × factor` → lo que se descuenta del stock |
| precio_unitario | DECIMAL(10,2) | precio por presentación, congelado |
| subtotal | DECIMAL(10,2) | `cantidad × precio_unitario` |

**pedido_estados** — historial para el seguimiento del cliente

| Campo | Tipo |
|---|---|
| id | INT PK |
| id_pedido | INT FK |
| estado | mismo ENUM que pedidos.estado |
| comentario | VARCHAR(200) NULL |
| id_usuario | INT FK NULL (admin que lo cambió; NULL = creado por el cliente) |
| fecha | DATETIME |

**movimientos_inventario** — toda variación de stock deja rastro

| Campo | Tipo | Notas |
|---|---|---|
| id_movimiento | INT PK | |
| id_producto | INT FK | |
| tipo | ENUM('entrada','salida','ajuste') | |
| cantidad | DECIMAL(10,3) | en unidad base, siempre positiva (el tipo da el signo) |
| stock_resultante | DECIMAL(10,3) | stock después del movimiento |
| motivo | VARCHAR(150) | "Compra a proveedor", "Venta PED-7K3Q9X", "Merma" |
| id_pedido | INT FK NULL | si viene de un pedido |
| id_usuario | INT FK | quién lo registró |
| fecha | DATETIME | |

### 3.3 Relaciones

```
categorias 1──N productos 1──N presentaciones
categorias 1──N atributos  1──N producto_atributos N──1 productos
clientes   1──N pedidos 1──N detalle_pedido N──1 productos
                pedidos 1──N pedido_estados N──1 usuarios (admin)
productos  1──N movimientos_inventario
```

- Una categoría tiene muchos productos; un cliente muchos pedidos; un pedido varios productos y un producto
  aparece en muchos pedidos (vía `detalle_pedido`).
- FKs con `ON DELETE RESTRICT` (por eso se usa borrado lógico).
- Índices: `productos(id_categoria, activo)`, `productos(nombre)` FULLTEXT o índice normal, `pedidos(id_cliente, fecha)`,
  `pedidos(estado)`, `producto_atributos(id_atributo, valor)`.

## 4. Reglas de negocio (implementar en `services/`)

1. **Precio de una línea:** `precio = presentacion.precio ?? producto.precio_base × presentacion.factor`.
2. **Total:** se recalcula en el servidor desde la BD al crear el pedido. Los precios que manda el navegador se ignoran.
3. **Validar stock** al crear: `sum(cantidad_base) por producto <= producto.stock`. Si no alcanza, error 409 con el detalle.
4. **Descontar stock al pasar a `confirmado`**, dentro de una **transacción** que:
   bloquea las filas (`SELECT ... FOR UPDATE`), vuelve a validar stock, resta `cantidad_base`,
   inserta un `movimiento_inventario` tipo `salida` por línea e inserta en `pedido_estados`.
5. **Cancelar un pedido ya confirmado** devuelve el stock con movimientos tipo `entrada`.
6. **Cotizaciones** no reservan ni descuentan stock. Pueden convertirse en pedido (copia del detalle, precios recalculados).
7. **Descuento** solo lo aplica el administrador, nunca el cliente; no puede superar el subtotal.
8. **Alerta de stock:** productos con `stock <= stock_minimo` se listan en el dashboard admin.
9. **Movimientos de inventario** (`POST /api/admin/inventario/movimientos`), siempre en unidad base:
   `entrada` suma, `salida` resta (nunca deja stock negativo), `ajuste` fija el stock al valor contado
   (se guarda la diferencia). El stock no se edita desde el formulario del producto.
10. **Al crear un producto** se crea su presentación base (factor 1) y el `stock_inicial` queda como movimiento de entrada.

### 4.1 Pedidos sin cuenta (cliente invitado)

**Al crear el pedido:**
1. El cliente llena sus datos en el checkout (documento, nombres, teléfono, correo, dirección).
2. Se busca en `clientes` por `numero_documento`:
   - si no existe → se inserta;
   - si existe → se actualizan teléfono, correo y dirección con los nuevos datos.
   Así un cliente frecuente queda con **un solo registro** y el admin ve todo su historial.
3. Se copian nombre, teléfono y dirección al propio pedido (lo que se usó en *ese* pedido no cambia aunque luego
   el cliente actualice sus datos).
4. Se genera un **código aleatorio** de 6 caracteres sin letras confusas (sin 0/O, 1/I/L): `PED-7K3Q9X`.
   Aleatorio y no correlativo para que nadie pueda adivinar el código de otro cliente probando números.
5. Se responde con el código; el frontend lo muestra en grande con botones de "copiar" y "enviar por WhatsApp".

**Al consultar:** `POST /api/pedidos/consulta` con `{codigo, numero_documento}`.
- Solo si **ambos coinciden** se devuelve el pedido (detalle + historial de estados).
- Si alguno no coincide → **404 con un mensaje genérico** ("No encontramos un pedido con esos datos"),
  sin decir cuál de los dos está mal.
- Se usa POST (y no GET con parámetros) para que el documento no quede en el historial del navegador ni en logs.

**Lo que NO se hace (por privacidad):** nunca se prellenan datos (dirección, teléfono) a partir del DNI que
escribe alguien, porque cualquiera podría escribir el DNI de otra persona y ver su dirección.
La comodidad de "recordar mis datos" la da el navegador del propio cliente (localStorage, ver frontend.md §3.5).

**Cancelación:** el cliente no cancela desde la web; lo pide por WhatsApp/teléfono y el admin cambia el estado.

## 5. Estados del pedido

```
pendiente ──► confirmado ──► en_preparacion ──► despachado ──► entregado
    │             │                │
    ├──► rechazado├──► cancelado   └──► cancelado
    └──► cancelado
```

| Desde | Puede pasar a | Quién |
|---|---|---|
| pendiente | confirmado, rechazado, cancelado | admin |
| confirmado | en_preparacion, cancelado | admin |
| en_preparacion | despachado, cancelado | admin |
| despachado | entregado | admin |
| entregado, cancelado, rechazado | — (finales) | — |

Cualquier transición no listada responde **409**. Cada cambio se registra en `pedido_estados`.

## 6. API REST

Formato: JSON, prefijo `/api`. Respuesta de error uniforme:

```json
{ "error": "Stock insuficiente", "detalles": { "id_producto": 12, "disponible": 4.0 } }
```

| Código | Uso |
|---|---|
| 200 / 201 | OK / creado |
| 400 | datos inválidos (con `detalles` por campo) |
| 401 | ruta admin sin sesión iniciada |
| 404 | no existe (o código + documento no coinciden) |
| 409 | conflicto: stock insuficiente, transición de estado inválida, correo duplicado |

Listados paginados: `?pagina=1&por_pagina=12` → `{ "items": [...], "total": 87, "pagina": 1, "por_pagina": 12 }`.

### Público

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/categorias` | categorías activas con sus atributos filtrables |
| GET | `/api/productos` | `?q=` (nombre o código), `?categoria=slug`, `?destacado=1`, `?orden=precio_asc\|precio_desc\|nombre`, filtros técnicos `?attr_<id_atributo>_min=&attr_<id>_max=` |
| GET | `/api/productos/<id>` | ficha completa: atributos, presentaciones con precio calculado, stock |

### Pedidos del cliente (público, sin cuenta)

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/pedidos/validar` | recibe el carrito, devuelve precios y totales recalculados + avisos de stock |
| POST | `/api/pedidos` | `{tipo, cliente:{tipo_documento, numero_documento, nombres, apellidos, razon_social, telefono, correo, direccion, distrito}, items:[{id_presentacion, cantidad}], observaciones}` → `{codigo, total}` |
| POST | `/api/pedidos/consulta` | `{codigo, numero_documento}` → detalle + historial de estados, o 404 genérico |

### Autenticación (solo administrador)

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/auth/login` | `{correo, password}` → crea sesión |
| POST | `/api/auth/logout` | |
| GET | `/api/auth/yo` | admin actual o 401 (el panel lo usa para saber si mostrar el login) |

### Administración (todo el blueprint exige sesión con `before_request`: ninguna ruta nueva queda sin proteger)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/admin/dashboard` | ventas del día/mes, pedidos pendientes, alertas de stock |
| GET, POST | `/api/admin/productos` | listar (incluye inactivos) / crear |
| PUT, DELETE | `/api/admin/productos/<id>` | editar / desactivar |
| POST | `/api/admin/productos/<id>/imagen` | subir foto (multipart) |
| CRUD | `/api/admin/categorias`, `/api/admin/atributos` | |
| CRUD | `/api/admin/productos/<id>/presentaciones` | |
| GET | `/api/admin/pedidos` | `?estado=&desde=&hasta=&q=` |
| PATCH | `/api/admin/pedidos/<id>/estado` | `{estado, comentario}` |
| PATCH | `/api/admin/pedidos/<id>/descuento` | `{descuento}` |
| GET, POST | `/api/admin/inventario/movimientos` | historial / registrar entrada o ajuste |
| GET | `/api/admin/clientes`, `/api/admin/clientes/<id>` | consulta con sus pedidos |
| GET | `/api/admin/reportes/ventas` | `?desde=&hasta=&agrupar=dia\|mes` |
| GET | `/api/admin/reportes/top-productos` | más vendidos en el periodo |

## 7. Seguridad (requisito de la prueba "accesos administrativos protegidos")

- Contraseñas con `generate_password_hash` (pbkdf2/scrypt). Mínimo 8 caracteres.
- Sesión Flask con cookie `HttpOnly`, `SameSite=Lax`; `SECRET_KEY` larga y solo en `.env`.
- `@admin_required` en **todas** las rutas `/api/admin/*`.
- Consulta de pedidos: solo con código + documento coincidentes, 404 genérico si no; códigos aleatorios (§4.1).
- Limitar intentos de consulta y de login (p. ej. 10 por minuto por IP, con un contador simple en memoria) para que no se puedan probar códigos o contraseñas a la fuerza.
- **Siempre consultas parametrizadas** (`cursor.execute(sql, params)`), nunca f-strings con datos del usuario.
- Subida de imágenes: solo `jpg/jpeg/png/webp`, máximo 2 MB (`MAX_CONTENT_LENGTH`), nombre con `secure_filename` + uuid.
- Validar en el servidor todo lo que llega (tipos, rangos, longitudes, DNI 8 dígitos, RUC 11 dígitos), aunque el frontend ya valide.
- `.env` y `uploads/` en `.gitignore`. Subir solo `.env.example`.
- Respuestas de error sin trazas internas (`debug=False` fuera de desarrollo).
- Si el frontend se publicara en otro dominio: Flask-CORS con origen explícito y `supports_credentials=True`.

## 8. Configuración y ejecución local

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
copy .env.example .env            # completar credenciales de MySQL
python database/init_db.py        # crea BD, tablas, datos de ejemplo y admin inicial
python database/cargar_catalogo.py  # carga los productos de database/catalogo/*.json (--simular para probar)
python run.py                     # http://localhost:5000
python -m pytest                  # pruebas (usa una BD aparte: ferreteria_test)
```

`.env.example`:

```
FLASK_ENV=development
SECRET_KEY=cambia-esto
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=ferreteria
ADMIN_NOMBRE=Administrador
ADMIN_CORREO=admin@ferreteria.local
ADMIN_PASSWORD=cambia-esta-clave
```

`ADMIN_*` solo se usa la primera vez: `init_db.py` crea ese administrador si la tabla `usuarios` está vacía.

## 9. Pruebas

- `pytest` con una BD de prueba (`ferreteria_test`) recreada desde `schema.sql` + `seed.sql`.
- Mínimo a cubrir: cálculo de precios con presentaciones, validación de stock, transiciones de estado válidas e
  inválidas, descuento/devolución de stock al confirmar/cancelar, 401 en rutas admin sin sesión, consulta con
  documento incorrecto devuelve 404, un segundo pedido con el mismo DNI reutiliza el cliente (no lo duplica).

## 10. Convenciones de código

- PEP 8, nombres en español coherentes con la BD (`obtener_producto`, `crear_pedido`).
- Una función de servicio = una regla de negocio; los blueprints no escriben SQL complejo.
- Commits pequeños en español: `feat(catalogo): filtro por categoría`, `fix(pedidos): validar stock al confirmar`.
