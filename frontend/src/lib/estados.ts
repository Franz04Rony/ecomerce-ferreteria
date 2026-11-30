import type { EstadoPedido } from './tipos';

export const ETIQUETA_ESTADO: Record<EstadoPedido, string> = {
  pendiente: 'Pendiente',
  confirmado: 'Confirmado',
  en_preparacion: 'En preparación',
  despachado: 'Despachado',
  entregado: 'Entregado',
  cancelado: 'Cancelado',
  rechazado: 'Rechazado',
};

export const FLUJO_NORMAL: EstadoPedido[] = ['pendiente', 'confirmado', 'en_preparacion', 'despachado', 'entregado'];

export const esFinal = (estado: EstadoPedido): boolean =>
  estado === 'entregado' || estado === 'cancelado' || estado === 'rechazado';
