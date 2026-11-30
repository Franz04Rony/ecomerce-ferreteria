// Tipos que reflejan las respuestas de la API (ver .claude/docs/backend.md §3 y §6).
// Si cambia el backend, actualizar aquí: TypeScript marcará los lugares afectados.

export type UnidadBase = 'unidad' | 'metro' | 'kg' | 'plancha' | 'caja';

export interface AtributoFiltro {
  id_atributo: number;
  id_categoria: number;
  nombre: string;
  unidad: string;
  filtrable: boolean;
  valor_min: number | null;
  valor_max: number | null;
}

export interface Categoria {
  id_categoria: number;
  nombre: string;
  slug: string;
  descripcion: string | null;
  imagen: string | null;
  total_productos: number;
  atributos: AtributoFiltro[]; // TODOS los atributos; filtrar por filtrable === true
}

export interface ListaItems<T> {
  items: T[];
}

export interface Presentacion {
  id_presentacion: number;
  nombre: string;
  factor: number;
  precio: number; // ya calculado por el servidor
  es_predeterminada: boolean;
  admite_decimales: boolean; // true solo para "Metro" / "Kilogramo"
}

export interface ProductoResumen {
  id_producto: number;
  codigo: string;
  nombre: string;
  id_categoria: number;
  categoria: string;
  categoria_slug: string;
  marca: string | null;
  unidad_base: UnidadBase;
  precio_base: number;
  precio_desde: number; // precio de la presentación predeterminada
  presentacion_desde: string; // p. ej. "Barra de 6 m"
  stock: number;
  stock_minimo: number;
  imagen: string | null;
  destacado: boolean;
  activo?: boolean; // solo lo envía el panel admin
}

export interface AtributoValor {
  id_atributo: number;
  nombre: string;
  unidad: string;
  valor: number;
}

export interface ProductoDetalle extends Omit<ProductoResumen, 'precio_desde' | 'presentacion_desde'> {
  descripcion: string | null;
  material: string | null;
  norma: string | null;
  peso_kg: number | null;
  creado_en: string;
  atributos: AtributoValor[];
  presentaciones: Presentacion[];
}

export interface Paginado<T> {
  items: T[];
  total: number;
  pagina: number;
  por_pagina: number;
}

export type EstadoPedido =
  | 'pendiente'
  | 'confirmado'
  | 'en_preparacion'
  | 'despachado'
  | 'entregado'
  | 'cancelado'
  | 'rechazado';

// ---------- Carrito y pedidos (tienda pública) ----------

export interface ItemCarrito {
  id_producto: number;
  id_presentacion: number;
  cantidad: number;
}

export interface LineaCalculada {
  id_producto: number;
  id_presentacion: number;
  codigo: string;
  nombre: string;
  presentacion: string;
  imagen: string | null;
  cantidad: number;
  factor: number;
  cantidad_base: number;
  unidad_base: UnidadBase;
  precio_unitario: number;
  subtotal: number;
}

export interface AvisoStock {
  id_producto: number;
  nombre: string;
  unidad_base?: UnidadBase;
  solicitado: number;
  disponible: number;
}

export interface CarritoValidado {
  lineas: LineaCalculada[];
  subtotal: number;
  total: number;
  avisos_stock: AvisoStock[];
}

export type TipoDocumento = 'DNI' | 'RUC' | 'CE';
export type TipoPedido = 'pedido' | 'cotizacion';

export interface DatosCliente {
  tipo_documento: TipoDocumento;
  numero_documento: string;
  nombres: string;
  apellidos?: string;
  razon_social?: string;
  telefono: string;
  correo?: string;
  direccion: string;
  distrito: string;
}

export interface NuevoPedido {
  tipo: TipoPedido;
  cliente: DatosCliente;
  items: { id_presentacion: number; cantidad: number }[];
  observaciones?: string;
}

export interface PedidoCreado {
  id_pedido: number;
  codigo: string;
  tipo: TipoPedido;
  total: number;
}

export interface LineaPedido {
  id_detalle: number;
  id_producto: number;
  id_presentacion: number;
  descripcion: string;
  cantidad: number;
  factor: number;
  cantidad_base: number;
  precio_unitario: number;
  subtotal: number;
}

export interface EventoEstado {
  estado: EstadoPedido;
  comentario: string | null;
  fecha: string;
  usuario?: string | null;
}

export interface PedidoPublico {
  id_pedido: number;
  codigo: string;
  tipo: TipoPedido;
  fecha: string;
  estado: EstadoPedido;
  subtotal: number;
  descuento: number;
  total: number;
  nombre_contacto: string;
  telefono_contacto: string;
  direccion_entrega: string;
  observaciones: string | null;
  lineas: LineaPedido[];
  historial: EventoEstado[];
}

export interface PedidoGuardado {
  codigo: string;
  fecha: string;
  total: number;
}

// ---------- Panel de administración ----------

export interface Admin {
  id_usuario: number;
  nombre: string;
  correo: string;
}

export interface PresentacionAdmin extends Presentacion {
  precio_especial: number | null; // null = se calcula como precio_base × factor
  activo: boolean;
}

export interface ProductoAdmin extends Omit<ProductoDetalle, 'presentaciones'> {
  activo: boolean;
  presentaciones: PresentacionAdmin[];
}

/** Cuerpo de POST/PUT /admin/productos. El PUT reemplaza TODO: enviar siempre el objeto completo. */
export interface ProductoEntrada {
  codigo: string;
  nombre: string;
  descripcion: string | null;
  id_categoria: number;
  marca: string | null;
  material: string | null;
  norma: string | null;
  unidad_base: UnidadBase;
  precio_base: number;
  stock_minimo: number;
  peso_kg: number | null;
  destacado: boolean;
  activo: boolean;
  stock_inicial?: number; // solo en alta
  atributos: Record<string, number>; // { "<id_atributo>": valor }
}

export interface PresentacionEntrada {
  nombre: string;
  factor: number;
  precio: number | null; // null = calculado
  es_predeterminada: boolean;
}

export interface Atributo {
  id_atributo: number;
  id_categoria: number;
  nombre: string;
  unidad: string;
  filtrable: boolean;
  orden: number;
}

export interface CategoriaAdmin {
  id_categoria: number;
  nombre: string;
  slug: string;
  descripcion: string | null;
  imagen: string | null;
  activo: boolean;
  total_productos: number;
  atributos: Atributo[];
}

export interface PedidoFila {
  id_pedido: number;
  codigo: string;
  tipo: TipoPedido;
  fecha: string;
  estado: EstadoPedido;
  total: number;
  nombre_contacto: string;
  subtotal?: number;
  descuento?: number;
  telefono_contacto?: string;
  tipo_documento?: TipoDocumento;
  numero_documento?: string;
}

export interface Dashboard {
  ventas_hoy: number;
  pedidos_hoy: number;
  ventas_mes: number;
  pedidos_mes: number;
  pedidos_pendientes: number;
  cotizaciones_pendientes: number;
  alertas_stock: {
    id_producto: number;
    codigo: string;
    nombre: string;
    unidad_base: UnidadBase;
    stock: number;
    stock_minimo: number;
  }[];
  ultimos_pedidos: PedidoFila[];
}

export interface Cliente {
  id_cliente: number;
  tipo_documento: TipoDocumento;
  numero_documento: string;
  nombres: string;
  apellidos: string | null;
  razon_social: string | null;
  telefono: string;
  correo: string | null;
  direccion: string;
  distrito: string;
  creado_en: string;
}

export interface PedidoAdmin extends PedidoPublico {
  cliente: Cliente;
  estados_siguientes: EstadoPedido[];
}

export interface ClienteFila extends Omit<Cliente, 'direccion'> {
  total_pedidos: number;
  total_comprado: number;
  ultimo_pedido: string | null;
}

export interface ClienteDetalle extends Cliente {
  pedidos: PedidoFila[];
}

export type TipoMovimiento = 'entrada' | 'salida' | 'ajuste';

export interface Movimiento {
  id_movimiento: number;
  fecha: string;
  tipo: TipoMovimiento;
  cantidad: number;
  stock_resultante: number;
  motivo: string;
  id_producto: number;
  codigo: string;
  producto: string;
  unidad_base: UnidadBase;
  id_pedido: number | null;
  codigo_pedido: string | null;
  usuario: string;
}

export interface ReporteVentas {
  desde: string;
  hasta: string;
  agrupar: 'dia' | 'mes';
  items: { periodo: string; pedidos: number; ventas: number; descuentos: number }[];
  total_ventas: number;
  total_pedidos: number;
}

export interface ReporteTop {
  desde: string;
  hasta: string;
  items: {
    id_producto: number;
    codigo: string;
    nombre: string;
    unidad_base: UnidadBase;
    cantidad_base: number;
    importe: number;
    pedidos: number;
  }[];
}
