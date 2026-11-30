# Frontend – Astro + TypeScript

> Contexto general en [proyecto.md](proyecto.md). Endpoints y formatos de datos en [backend.md §6](backend.md).

## 1. Tecnologías y principios

- **Astro 6 en modo estático + TypeScript estricto.** Sin React/Vue/Svelte: la interactividad va en `<script>`
  dentro de cada componente o página. El build genera HTML/CSS/JS puro en `frontend/dist/`, que sirve Flask.
- Por qué Astro: componentes y layouts (header, tarjetas, tablas se escriben una vez) y revisión de tipos
  antes de ejecutar (`npm run check`). El resultado sigue siendo HTML5, CSS3 y JavaScript, como pide el plan.
- **Los datos se cargan en el navegador** con `fetch` vía `src/lib/api.ts` (stock y precios cambian; no se
  generan en el build). Las páginas Astro solo dan la estructura.
- **Mobile-first:** se diseña primero para 360 px; los maestros de obra consultan desde el celular en la obra.
- Rápido con datos móviles: imágenes `loading="lazy"`, formato `webp`, sin librerías pesadas.
- Accesible: contraste AA, `alt` en imágenes, `label` en todos los campos, foco visible, botones táctiles ≥ 44 px.
- La UI nunca es la única barrera de seguridad: ocultar un botón admin no lo protege, el backend valida.

## 2. Estructura de carpetas

```
frontend/
├── astro.config.mjs           output 'static' + proxy de /api y /uploads a Flask (:5000) en desarrollo
├── tsconfig.json              TypeScript estricto, alias @/* → src/*
├── package.json               scripts: dev, check, build (= check + build), preview
├── public/                    archivos copiados tal cual: favicon, logo, imágenes fijas
└── src/
    ├── pages/                 una ruta por archivo (/catalogo → catalogo.astro)
    │   ├── index.astro        Página principal
    │   ├── catalogo.astro     Catálogo con búsqueda y filtros (estado en la URL)
    │   ├── producto.astro     Ficha técnica (/producto?id=12)
    │   ├── carrito.astro
    │   ├── checkout.astro     Datos del cliente, confirmación y pantalla de éxito (sin cuenta)
    │   ├── seguimiento.astro  Consultar pedido con código + DNI/RUC
    │   ├── 404.astro
    │   └── admin/
    │       ├── login.astro      Único login del sistema (?volver=)
    │       ├── index.astro      Dashboard
    │       ├── productos.astro  Listado con filtros y paginación
    │       ├── producto.astro   Alta (sin id) y edición (?id=): datos, ficha técnica, presentaciones, foto
    │       ├── categorias.astro Categorías y sus atributos
    │       ├── pedidos.astro    Listado con filtros
    │       ├── pedido.astro     Detalle (?id=): estado, descuento, historial, imprimir
    │       ├── inventario.astro Movimientos e historial
    │       ├── clientes.astro   Listado + detalle en <dialog>
    │       └── reportes.astro   Ventas (tabla + barras CSS) y top de productos
    ├── layouts/
    │   ├── LayoutBase.astro   <head>, Header, Footer, estilos globales, #toasts, Modal (tienda pública)
    │   └── LayoutAdmin.astro  sidebar + verificación de sesión; Props {titulo, publica?} (panel)
    ├── components/            Header, Footer, Buscador, Modal (PascalCase)
    ├── lib/                   código TypeScript reutilizable (sin HTML de páginas)
    │   ├── api.ts             único acceso a la API: get/post/put/patch/delete/subir (FormData); ApiError(status, mensaje, detalles);
    │   │                      mensajeDeError(); un 401 en /admin/* redirige a /admin/login?volver=
    │   ├── tipos.ts           interfaces de las respuestas de la API (públicas y de admin)
    │   ├── formato.ts         soles(), fecha(), fechaCorta(), cantidad(), nombreUnidad(), escaparHtml()
    │   ├── plantillas.ts      HTML escapado para listados: tarjetas, badges de stock/estado, paginación, línea de tiempo, urlImagen()
    │   ├── estados.ts         etiquetas y flujo de EstadoPedido
    │   ├── formularios.ts     mostrarErrores(), limpiarErrores(), conEnvio() (botón deshabilitado al enviar)
    │   ├── aviso.ts           toast()
    │   ├── modal.ts           confirmar(mensaje): Promise<boolean> (con components/Modal.astro)
    │   ├── negocio.ts         datos del negocio (placeholders con TODO), enlaceWhatsApp()
    │   ├── carrito.ts         estado del carrito en localStorage (evento 'carrito:cambio')
    │   ├── misPedidos.ts      datos del cliente y códigos de pedido guardados en este dispositivo
    │   ├── auth.ts            exigirAdmin(), sesionActual(), cerrarSesion(), rutaRetornoSegura(), alAdminListo()
    │   └── adminUi.ts         htmlTabla(), leerParams()/escribirParams()/queryString(), manejarError(), manejarErrorConPrefijo()
    └── styles/
        ├── global.css         variables, reset, botones y utilidades comunes
        ├── componentes.css    componentes compartidos (badges, tablas, campos, toasts, modal, línea de tiempo…)
        └── admin.css          layout y piezas del panel (+ @media print)
```

- Rutas con **formato carpeta** (default de Astro): `/catalogo` se genera como `dist/catalogo/index.html`.
  Flask debe servir `dist/` resolviendo `/<ruta>` → `<ruta>/index.html` (ver backend.md §2).
- Parámetros dinámicos por query string (`/producto?id=12`), no rutas `[id].astro`, porque el sitio es estático
  y los productos se crean desde el panel sin volver a compilar.
- Estilos de un componente en su propio `<style>` (Astro los aísla); lo compartido va en `global.css`.
  Para HTML generado por JS dentro de un componente usar `:global(.clase)`.

### Flujo de trabajo

```bash
cd frontend
npm install
npm run dev        # http://localhost:4321  (Flask debe correr en :5000 para que /api responda)
npm run check      # revisión de tipos
npm run build      # check + genera dist/ para producción
```

Requiere Node ≥ 22.12.

## 3. Entorno público (cliente)

### 3.1 Página principal (`index.astro`)
- Nombre y logotipo del negocio; información general (ubicación en Huancayo, horario, WhatsApp, teléfono).
- Buscador visible arriba (lleva a `/catalogo?q=`).
- Accesos a categorías (tarjetas con imagen).
- Promociones y productos destacados (`GET /api/productos?destacado=1`).
- Acceso rápido al catálogo y al carrito (ícono con contador en el header).

### 3.2 Catálogo (`catalogo.astro`)
- Grilla de tarjetas: foto, nombre, código, precio desde (presentación predeterminada), badge de disponibilidad.
- Búsqueda por **nombre o código**, filtro por categoría, orden (precio, nombre).
- **Filtros técnicos** por medidas según la categoría elegida (vienen de `GET /api/categorias` → atributos filtrables):

| Categoría | Filtros |
|---|---|
| Perfiles cuadrados | Ancho, alto, espesor, longitud |
| Perfiles redondos | Diámetro, espesor, longitud |
| Ángulos | Alas, espesor, longitud |
| Platinas | Ancho, espesor, longitud |
| Planchas | Largo, ancho, espesor |
| Canales U | Altura, alas, espesor |
| Vigas H | Altura, ancho, peso |

- Los filtros se reflejan en la URL (`?categoria=planchas&attr_5_min=2`) para poder compartir el enlace y usar "atrás".
- En móvil los filtros van en un panel desplegable; en escritorio, barra lateral.
- Paginación o "Cargar más"; estados de **cargando**, **sin resultados** y **error**.

Disponibilidad (badge):

| Condición | Texto | Color |
|---|---|---|
| stock > stock_mínimo | Disponible | verde |
| 0 < stock ≤ stock_mínimo | Últimas unidades | ámbar |
| stock = 0 | Agotado (se puede cotizar) | gris |

### 3.3 Ficha de producto (`producto.astro`, `/producto?id=`)
- Foto grande, nombre, código, marca, material, norma de fabricación.
- **Tabla de especificaciones técnicas** (atributo + valor + unidad).
- Selector de **presentación / unidad de venta** (p. ej. "Barra de 6 m" o "Por metro") con el precio de cada una.
- Cantidad (acepta decimales solo si la presentación es por metro o kg), botón "Agregar al carrito".
- Stock mostrado en la presentación elegida: "Disponible: 14 barras (84 m)".

### 3.4 Carrito (`carrito.astro`)
- Agregar, modificar cantidades, eliminar, **cambiar unidad de venta** por línea.
- Subtotal por línea y total. El descuento no aparece en el carrito: lo aplica el admin después y se ve en el seguimiento.
- Antes de confirmar llama a `POST /api/pedidos/validar` (solo usa `items: [{id_presentacion, cantidad}]`):
  **los precios y el total que se muestran son los del servidor**. Respuesta real:
  `{lineas, subtotal, total, avisos_stock}`; cada línea trae `id_producto`, `codigo`, `nombre`, `presentacion`, `imagen`,
  `cantidad`, `factor`, `cantidad_base`, `unidad_base`, `precio_unitario`, `subtotal`.
- `avisos_stock` es **por producto y en unidad base** (`{id_producto, nombre, unidad_base, solicitado, disponible}`):
  se muestra en las líneas de ese producto. Errores 400 que fallan toda la llamada: carrito vacío, más de 50 ítems,
  `detalles.presentaciones_no_disponibles` (se quitan del carrito y se revalida) y decimales no permitidos (`detalles.id_presentacion`).
- No requiere cuenta: el botón "Continuar" lleva directo al checkout.

Estructura en `localStorage` (clave `carrito`):

```json
[{ "id_producto": 12, "id_presentacion": 30, "cantidad": 3 }]
```

Solo se guardan IDs y cantidades: nombres y precios siempre se piden al servidor (pueden cambiar).

### 3.5 Checkout (`checkout.astro`) — sin cuenta
- Formulario: tipo y número de documento (DNI / RUC / CE), nombres, apellidos, razón social, teléfono, correo
  (opcional), dirección de entrega, distrito.
- Validación (navegador y servidor; los errores del servidor llegan como `cliente.<campo>`):
  DNI 8 dígitos; **RUC 11 dígitos y empieza con 10, 15, 17 o 20**; CE 8–12 alfanuméricos;
  **apellidos obligatorios si DNI/CE; razón social obligatoria si RUC**; dirección mínimo 5 caracteres;
  **distrito obligatorio**; teléfono exactamente 9 dígitos; correo válido si se llena.
- Casilla **"Recordar mis datos en este dispositivo"** (marcada por defecto): guarda el formulario en localStorage
  para prellenarlo la próxima vez. Es solo del navegador del cliente; el servidor nunca prellena datos.
- Elegir **Pedido** o **Solicitar cotización**. Observaciones.
- Confirmar → `POST /api/pedidos` → **pantalla de éxito**:
  - el código en grande (`PED-7K3Q9X`) con botón **Copiar**;
  - botón **Enviar a mi WhatsApp** (`https://wa.me/?text=...` con el código y el enlace de seguimiento);
  - mensaje: "Guarda este código. Para consultar tu pedido necesitarás el código y tu DNI/RUC.";
  - se vacía el carrito y el código se guarda en `mis_pedidos` (localStorage).

### 3.6 Seguimiento de pedido (`seguimiento.astro`)
- Formulario con **código de pedido** y **DNI/RUC** → `POST /api/pedidos/consulta`.
- Si en este dispositivo hay pedidos guardados (`mis_pedidos`), se listan arriba como accesos rápidos
  ("Tus pedidos recientes en este equipo"); al tocar uno se rellena el código y, si se recordaron los datos, el documento.
- Resultado: detalle del pedido y **línea de tiempo de estados**
  `Pendiente → Confirmado → En preparación → Despachado → Entregado` (cancelado/rechazado en rojo).
- Si no coincide: "No encontramos un pedido con esos datos. Revisa el código y tu documento."
- Botón "¿Necesitas cambiar o cancelar tu pedido? Escríbenos por WhatsApp" (número del negocio).
- Enlace "Consultar mi pedido" visible en el header y el footer de todas las páginas.

Claves de localStorage:

```json
"datos_cliente": { "tipo_documento": "DNI", "numero_documento": "45678912", "nombres": "...", "telefono": "...", "direccion": "..." }
"mis_pedidos":   [{ "codigo": "PED-7K3Q9X", "fecha": "2026-12-03T10:15:00", "total": 452.50 }]
```

## 4. Entorno administrativo (`/admin`)

Panel privado, el único lugar con login. El panel no se enlaza desde la tienda pública (se entra escribiendo `/admin/`).
Layout: barra lateral con menú (colapsable en móvil con hamburguesa) + contenido. Tablas con búsqueda y paginación.

**Patrón de las páginas admin** (`LayoutAdmin.astro`):
1. El `<main>` del layout nace `hidden`. Su script llama `exigirAdmin()` (`GET /api/auth/yo`); sin sesión redirige a
   `/admin/login?volver=<ruta actual>` y no se muestra nada.
2. Con sesión: muestra el nombre y "Cerrar sesión", quita `hidden` y dispara en `document` el evento `admin:listo`
   (además deja `document.documentElement.dataset.adminListo = '1'`).
3. Cada página arranca su lógica con `alAdminListo(() => ...)` de `lib/auth.ts` (ejecuta ya si el evento pasó). Nunca pide datos antes.
4. Si una llamada devuelve 401 (sesión vencida), `api.ts` redirige igual con `?volver=`.
5. `login.astro` usa `<LayoutAdmin publica>` (sin sidebar ni verificación), lee `?volver=` y solo vuelve a rutas que
   pasan `rutaRetornoSegura()` (empiezan con `/admin`, nunca el login ni URLs externas: evita open redirect).

Reglas del panel:
- **El `PUT /admin/productos/<id>` reemplaza todo**: se envía siempre el objeto completo armado por la única función
  `armarProductoEntrada()` de `admin/producto.astro` (incluye `atributos` como objeto `{"<id_atributo>": valor}`,
  `destacado` y `activo`). `stock_inicial` solo en el alta; el stock no se edita ahí (usar Inventario).
- Los botones de cambio de estado de un pedido se pintan desde `estados_siguientes` que devuelve el servidor.
- Eliminar un atributo es **físico y en cascada** (borra sus valores en los productos): modal de advertencia.
- Formularios de una misma página con campos de igual nombre usan prefijos (`pr_`, `cat_`, `at_`) y `manejarErrorConPrefijo()`.

| Página | Funciones |
|---|---|
| Dashboard | Ventas del día y del mes, pedidos pendientes, **alertas de stock crítico**, accesos rápidos |
| Productos | Registrar, editar, desactivar; precios; foto (vista previa antes de subir); atributos técnicos según la categoría; presentaciones con factor |
| Categorías | CRUD de categorías y de sus atributos/filtros |
| Pedidos | Filtrar por estado/fecha/cliente; ver detalle; **cambiar estado** (solo transiciones válidas); aplicar descuento; imprimir |
| Inventario | Registrar entradas (compra a proveedor) y ajustes; historial de movimientos por producto |
| Clientes | Consultar datos y pedidos de cada cliente |
| Reportes | Ventas por día/mes (tabla + barras CSS, sin librerías) y productos más vendidos |

Acciones destructivas (desactivar producto, cancelar pedido) piden confirmación en un modal.

## 5. Guía visual

Estilo sobrio e "industrial": acero, contraste alto, legible al sol.

```css
:root {
  --color-primario: #1f3a5f;     /* azul acero: header, botones principales */
  --color-acento:   #f28c28;     /* naranja seguridad: llamadas a la acción, precios */
  --color-fondo:    #f4f5f7;
  --color-superficie: #ffffff;
  --color-texto:    #1c1f23;
  --color-texto-suave: #5b6470;
  --color-borde:    #d9dde3;
  --color-exito:    #2e7d32;
  --color-alerta:   #b26a00;
  --color-error:    #c62828;
  --radio: 8px;
  --espacio: 1rem;
  --fuente: system-ui, "Segoe UI", Roboto, sans-serif;
}
```

- Breakpoints (mobile-first, `min-width`): `600px` tablet, `900px` escritorio, `1200px` ancho.
- Grilla del catálogo: 2 columnas en móvil, 3 en tablet, 4 en escritorio.
- Clases con nombres en español y estilo BEM simple: `.tarjeta-producto`, `.tarjeta-producto__precio`, `.boton--primario`.
- Íconos SVG inline (sin fuentes de íconos pesadas).

## 6. Formatos

```ts
// src/lib/formato.ts
export const soles = (n: number): string => new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' }).format(n); // S/ 1,234.50
export const fecha = (iso: string): string => new Date(iso).toLocaleString('es-PE', { dateStyle: 'medium', timeStyle: 'short' });
```

- Medidas con su unidad: `1.5 mm`, `6 m`, `25.4 kg/m`. Pulgadas como texto en el nombre si el negocio las usa (`1" x 1"`).

## 7. Convenciones de TypeScript y Astro

- TypeScript estricto: sin `any`; tipar respuestas con las interfaces de `src/lib/tipos.ts` (`api.get<Paginado<ProductoResumen>>(...)`).
- Importar con el alias `@/` (`import { api } from '@/lib/api'`), nunca rutas relativas largas.
- Componentes `.astro` en PascalCase con `interface Props`; funciones y variables en español camelCase (`cargarProductos`).
- Si un bloque de HTML se repite en dos páginas, pasa a ser un componente en `src/components/`.
- `async/await`, funciones pequeñas.
- Todas las llamadas pasan por `src/lib/api.ts`; ninguna página usa `fetch` directo.
- Construir HTML con `textContent` o escapando valores: **nunca insertar con `innerHTML` texto que venga del usuario o de la BD sin escapar** (XSS).
- Manejo de errores: 401 (solo en el panel) → redirigir a `/admin/login` guardando la página de retorno;
  400/409 → mostrar `error` y `detalles` junto al campo; otros → toast genérico.
- Deshabilitar el botón de envío mientras se procesa (evita pedidos duplicados).

## 8. Checklist por página antes de darla por terminada

- [ ] `npm run build` pasa sin errores (incluye `astro check`).
- [ ] Se ve bien en 360 px, 768 px y 1280 px, sin scroll horizontal.
- [ ] Estados de carga, vacío y error implementados.
- [ ] Funciona con teclado y los campos tienen `label`.
- [ ] Sin errores en la consola del navegador.
- [ ] Precios en formato `S/` y cantidades con su unidad.
