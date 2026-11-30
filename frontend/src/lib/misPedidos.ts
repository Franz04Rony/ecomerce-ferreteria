// Datos del cliente y códigos de pedido recordados en ESTE dispositivo (nunca se piden al servidor).
import type { DatosCliente, PedidoGuardado } from './tipos';

const CLAVE_DATOS = 'datos_cliente';
const CLAVE_PEDIDOS = 'mis_pedidos';
const MAX_PEDIDOS = 10;

export function guardarDatosCliente(datos: DatosCliente): void {
  try {
    localStorage.setItem(CLAVE_DATOS, JSON.stringify(datos));
  } catch {
    // ignorar
  }
}

export function leerDatosCliente(): Partial<DatosCliente> | null {
  try {
    const crudo = localStorage.getItem(CLAVE_DATOS);
    if (!crudo) return null;
    const datos: unknown = JSON.parse(crudo);
    if (datos === null || typeof datos !== 'object' || Array.isArray(datos)) return null;
    return datos as Partial<DatosCliente>;
  } catch {
    return null;
  }
}

export function olvidarDatosCliente(): void {
  try {
    localStorage.removeItem(CLAVE_DATOS);
  } catch {
    // ignorar
  }
}

export function leerPedidos(): PedidoGuardado[] {
  try {
    const crudo = localStorage.getItem(CLAVE_PEDIDOS);
    if (!crudo) return [];
    const datos: unknown = JSON.parse(crudo);
    if (!Array.isArray(datos)) return [];
    return datos
      .filter(
        (p): p is PedidoGuardado =>
          p !== null &&
          typeof p === 'object' &&
          typeof (p as PedidoGuardado).codigo === 'string' &&
          typeof (p as PedidoGuardado).fecha === 'string' &&
          typeof (p as PedidoGuardado).total === 'number',
      )
      .slice(0, MAX_PEDIDOS);
  } catch {
    return [];
  }
}

export function registrarPedido(pedido: PedidoGuardado): void {
  const lista = [pedido, ...leerPedidos().filter((p) => p.codigo !== pedido.codigo)].slice(0, MAX_PEDIDOS);
  try {
    localStorage.setItem(CLAVE_PEDIDOS, JSON.stringify(lista));
  } catch {
    // ignorar
  }
}
