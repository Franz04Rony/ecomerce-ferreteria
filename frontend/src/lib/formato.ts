const formatoSoles = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });

/** 1234.5 → "S/ 1,234.50" */
export const soles = (monto: number): string => formatoSoles.format(monto);

/** ISO → "3 dic 2026, 10:15" */
export const fecha = (iso: string): string =>
  new Date(iso).toLocaleString('es-PE', { dateStyle: 'medium', timeStyle: 'short' });

/** Escapa texto para insertarlo en HTML de forma segura (evita XSS). */
export const escaparHtml = (texto: string): string =>
  texto
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

/** "2026-12-03" → "3 dic 2026"; "2026-12" → "dic 2026". Sin Date: evita el corrimiento por zona horaria. */
export const fechaCorta = (isoFecha: string): string => {
  const [anio, mes, dia] = isoFecha.slice(0, 10).split('-');
  const nombreMes = MESES[Number(mes) - 1];
  if (!anio || !nombreMes) return isoFecha;
  return dia ? `${Number(dia)} ${nombreMes} ${anio}` : `${nombreMes} ${anio}`;
};

const NOMBRES_UNIDAD: Record<string, [string, string]> = {
  metro: ['m', 'm'],
  kg: ['kg', 'kg'],
  unidad: ['unidad', 'unidades'],
  plancha: ['plancha', 'planchas'],
  caja: ['caja', 'cajas'],
};

/** ('unidad', 14) → "unidades"; ('metro', 2) → "m" */
export const nombreUnidad = (unidad: string, n: number): string => {
  const par = NOMBRES_UNIDAD[unidad];
  if (!par) return unidad;
  return n === 1 ? par[0] : par[1];
};

/** (84, 'metro') → "84 m"; (14, 'unidad') → "14 unidades" */
export const cantidad = (n: number, unidadBase: string): string => {
  const numero = new Intl.NumberFormat('es-PE', { maximumFractionDigits: 3 }).format(n);
  return `${numero} ${nombreUnidad(unidadBase, n)}`;
};
