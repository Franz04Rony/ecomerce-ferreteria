# Proyecto: E-commerce de ferretería para construcciones metálicas

> Documento de contexto general. Léelo antes que [backend.md](backend.md) y [frontend.md](frontend.md).
> Fuente original: `Proyecto Diciembre 2026.docx` (plan de trabajo CETPRO).

## 1. Resumen

| Dato | Valor |
|---|---|
| Nombre | Desarrollo e implementación de un aplicativo web para la comercialización y venta de productos de ferretería para construcciones metálicas |
| Contexto | Proyecto formativo CETPRO – Plataformas y Servicios de TI |
| Ubicación del negocio | Huancayo, Perú |
| Duración | 4 semanas |
| Producto final | Aplicación web funcional de comercio electrónico, responsive y documentada |
| Moneda | Soles (PEN), formato `S/ 1,234.50` |
| Idioma de la UI | Español (Perú) |

**Problema:** las ferreterías trabajan con cuadernos, hojas de cálculo y atención presencial. Los clientes
(maestros de obra, talleres de carpintería metálica, fabricantes de estructuras y techos metálicos) no pueden
consultar precios, fichas técnicas ni stock a distancia, y los registros manuales generan errores en pedidos e inventario.

**Solución:** catálogo digital con fichas técnicas + carrito + pedidos/cotizaciones + panel administrativo
con control de inventario y reportes.

## 2. Usuarios (roles)

| Rol | ¿Tiene cuenta? | Qué hace |
|---|---|---|
| Cliente | **No** (compra como invitado) | Navega el catálogo, busca, filtra, arma el carrito, envía pedidos/cotizaciones llenando sus datos y consulta el estado con **código de pedido + DNI/RUC**. |
| Administrador | Sí (único rol con login) | Productos, categorías, precios, stock, pedidos y estados, clientes y reportes. |

**Por qué no hay registro de clientes:** es lo más simple para el usuario (un maestro de obra no quiere crear
contraseñas) y para el proyecto (sin registro, login, recuperación de contraseña ni sesiones de cliente).
El "registro de clientes" del plan se cumple igual: los datos se guardan en la tabla `clientes` al hacer el pedido.
Ver backend.md §4.1.

Perfil típico del cliente: 18–60 años, consulta desde el celular en obra → **mobile-first obligatorio**.

## 3. Stack tecnológico (definido en el plan)

| Capa | Tecnología |
|---|---|
| Frontend | Astro 6 (estático) + TypeScript → genera HTML5, CSS3 y JavaScript |
| Backend | Python 3.12 + Flask |
| Base de datos | MySQL 8 (vía XAMPP o MySQL Server) |
| Herramientas | VS Code, Git y GitHub |

## 4. Arquitectura elegida

```
navegador ──► Flask (un solo servidor, puerto 5000)
               ├── /            → frontend/dist/ (HTML, CSS, JS generados por Astro)
               ├── /api/...     → API REST en JSON (blueprints)
               └── /uploads/... → fotos de productos subidas por el admin
                       │
                       ▼
                    MySQL
```

- **Frontend y backend separados en carpetas**, pero servidos por el mismo Flask → mismo origen, sin CORS,
  y la sesión funciona con cookie.
- El frontend es un proyecto **Astro** que se compila a HTML estático (`npm run build` → `frontend/dist/`).
  Obtiene los datos con `fetch()` a `/api/...`. No se usan plantillas Jinja.
- En desarrollo corren dos servidores: Astro (`:4321`) con proxy de `/api` hacia Flask (`:5000`).
- Si en el futuro se publica el frontend aparte, solo habría que habilitar CORS (ver backend.md).

## 5. Estructura de carpetas del repositorio

```
proyecto-julito/
├── .claude/
│   ├── agents/        planner, implementer, debugger
│   └── docs/          proyecto.md, backend.md, frontend.md
├── backend/           API Flask + scripts SQL   (detalle en backend.md)
├── frontend/          proyecto Astro + TypeScript (detalle en frontend.md)
└── Proyecto Diciembre 2026.docx
```

## 6. Alcance: MVP primero

El plan recomienda **priorizar el MVP antes de funcionalidades avanzadas**.

| Prioridad | Funcionalidad |
|---|---|
| **MVP (obligatorio)** | Página principal, catálogo con búsqueda y filtro por categoría, ficha de producto, carrito con unidades de venta, confirmar pedido como invitado, consulta de pedido por código + documento, panel admin con login (CRUD productos y categorías, gestión de pedidos y estados, stock), diseño responsive, acceso admin protegido. |
| **Fase 2 (si hay tiempo)** | Filtros técnicos por medidas, cotizaciones formales, alertas de stock mínimo, movimientos de inventario con historial, reportes de ventas con gráficos, promociones/descuentos. |
| **Fuera de alcance** | Pasarela de pago, integración con transporte, facturación electrónica SUNAT. Se mencionan como evolución futura. |

## 7. Cronograma (4 semanas)

| Semana | Actividades |
|---|---|
| 1 | Problema y necesidades, requerimientos, prototipos de interfaces, diseño de BD |
| 2 | Diseño de BD (cierre), estructura del proyecto, página principal, catálogo |
| 3 | Carrito, registro de clientes, módulo de pedidos, panel de administración |
| 4 | Integración con MySQL, pruebas y corrección, documentación técnica, sustentación |

## 8. Pruebas de aceptación (control de calidad)

| Prueba | Resultado esperado |
|---|---|
| Visualización de productos | Los productos aparecen correctamente con foto, precio y stock. |
| Registro de productos | El administrador puede registrar nuevos productos. |
| Actualización de productos | Se pueden modificar precios y descripciones. |
| Carrito de compras | Permite agregar, cambiar cantidad y eliminar productos. |
| Cálculo de compra | Subtotales, descuentos y total correctos (incluye conversión de unidades). |
| Registro de pedidos | Los pedidos se guardan en MySQL con su detalle y los datos del cliente. |
| Consulta de pedido | Con código + DNI/RUC correctos se ve el estado; con datos incorrectos no se muestra nada. |
| Diseño adaptable | Se ve bien en celular (360 px) y en computadora. |
| Seguridad | Las rutas administrativas rechazan a usuarios sin rol autorizado. |

## 9. Reglas de negocio clave (resumen)

1. **Unidades comerciales vs. físicas:** una barra de 6 m puede venderse como "barra" o "por metro". El stock se
   guarda siempre en la unidad base y cada presentación tiene un factor de conversión. Ver backend.md §3.
2. **Estados del pedido:** `pendiente → confirmado → en_preparacion → despachado → entregado`, más `cancelado`
   y `rechazado`. Ver backend.md §5.
3. **El stock se descuenta al confirmar** el pedido (no al crearlo) y se devuelve si se cancela después.
4. **El precio se congela** en el detalle del pedido: cambiar el precio del producto no altera pedidos antiguos.
5. **El total lo calcula el servidor**, nunca se confía en el total enviado por el navegador.
6. **Compra sin cuenta:** el cliente se identifica por su DNI/RUC; consulta su pedido con código + documento.

## 10. Glosario del rubro

| Término | Significado |
|---|---|
| Perfil cuadrado / rectangular | Tubo de sección cuadrada o rectangular (ancho × alto × espesor). |
| Perfil redondo | Tubo de sección circular (diámetro × espesor). |
| Ángulo | Perfil en "L" (alas × espesor). |
| Platina | Barra plana (ancho × espesor). |
| Plancha | Lámina de acero (largo × ancho × espesor). |
| Canal U | Perfil en "U" (altura × alas × espesor). |
| Viga H | Perfil estructural en "H" (altura × ancho × peso por metro). |
| Electrodo, disco de corte | Consumibles de soldadura y corte (se venden por unidad, caja o kg). |
| RUC | Registro Único de Contribuyentes (11 dígitos), para clientes empresa. |
| DNI | Documento Nacional de Identidad (8 dígitos). |
