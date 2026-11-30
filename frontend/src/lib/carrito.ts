// Carrito en localStorage: solo IDs y cantidades (precios y nombres siempre vienen del servidor).
import type { ItemCarrito } from './tipos';

const CLAVE = 'carrito';

function esItem(x: unknown): x is ItemCarrito {
  if (x === null || typeof x !== 'object') return false;
  const o = x as Record<string, unknown>;
  return (
    Number.isInteger(o.id_producto) &&
    Number.isInteger(o.id_presentacion) &&
    typeof o.cantidad === 'number' &&
    Number.isFinite(o.cantidad) &&
    o.cantidad > 0
  );
}

export function leerCarrito(): ItemCarrito[] {
  try {
    const crudo = localStorage.getItem(CLAVE);
    if (!crudo) return [];
    const datos: unknown = JSON.parse(crudo);
    if (!Array.isArray(datos)) return [];
    return datos.filter(esItem).map((i) => ({
      id_producto: i.id_producto,
      id_presentacion: i.id_presentacion,
      cantidad: i.cantidad,
    }));
  } catch {
    return [];
  }
}

export function guardarCarrito(items: ItemCarrito[]): void {
  try {
    localStorage.setItem(CLAVE, JSON.stringify(items));
  } catch {
    // almacenamiento lleno o bloqueado: el carrito simplemente no se guarda
  }
  window.dispatchEvent(new CustomEvent('carrito:cambio'));
}

const redondear = (n: number): number => Math.round(n * 1000) / 1000;

export function agregar(item: ItemCarrito): void {
  const items = leerCarrito();
  const existente = items.find((i) => i.id_presentacion === item.id_presentacion);
  if (existente) existente.cantidad = redondear(existente.cantidad + item.cantidad);
  else items.push({ ...item });
  guardarCarrito(items);
}

export function cambiarCantidad(idPresentacion: number, cantidad: number): void {
  const items = leerCarrito();
  const item = items.find((i) => i.id_presentacion === idPresentacion);
  if (!item) return;
  item.cantidad = redondear(cantidad);
  guardarCarrito(items);
}

/** Cambia la presentación de una línea; si ya existía la nueva, suma las cantidades. */
export function cambiarPresentacion(idVieja: number, idNueva: number): void {
  if (idVieja === idNueva) return;
  const items = leerCarrito();
  const vieja = items.find((i) => i.id_presentacion === idVieja);
  if (!vieja) return;
  const nueva = items.find((i) => i.id_presentacion === idNueva);
  if (nueva) {
    nueva.cantidad = redondear(nueva.cantidad + vieja.cantidad);
    guardarCarrito(items.filter((i) => i !== vieja));
  } else {
    vieja.id_presentacion = idNueva;
    guardarCarrito(items);
  }
}

export function quitarVarias(ids: number[]): void {
  guardarCarrito(leerCarrito().filter((i) => !ids.includes(i.id_presentacion)));
}

export const quitar = (idPresentacion: number): void => quitarVarias([idPresentacion]);

export const vaciar = (): void => guardarCarrito([]);

export const contarLineas = (): number => leerCarrito().length;
