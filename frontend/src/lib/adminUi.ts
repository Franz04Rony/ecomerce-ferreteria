// Utilidades compartidas por las páginas del panel.
import { ApiError, mensajeDeError } from './api';
import { toast } from './aviso';
import { escaparHtml as e } from './formato';
import { mostrarErrores } from './formularios';

export interface Columna {
  titulo: string;
  numerica?: boolean;
}

/** Celda: un string (se escapa aquí) o { html } ya construido con escape. */
export type Celda = string | { html: string };

export function htmlTabla(columnas: Columna[], filas: Celda[][], clase = ''): string {
  const celda = (c: Celda) => (typeof c === 'string' ? e(c) : c.html);
  const cab = columnas.map((c) => `<th scope="col"${c.numerica ? ' class="num"' : ''}>${e(c.titulo)}</th>`).join('');
  const cuerpo = filas
    .map((f) => `<tr>${f.map((c, i) => `<td${columnas[i]?.numerica ? ' class="num"' : ''}>${celda(c)}</td>`).join('')}</tr>`)
    .join('');
  return `<div class="tabla-contenedor"><table class="tabla ${e(clase)}"><thead><tr>${cab}</tr></thead><tbody>${cuerpo}</tbody></table></div>`;
}

type Params = Record<string, string | number | null | undefined>;

/** Parámetros de la URL actual como objeto plano. */
export function leerParams(): Record<string, string> {
  return Object.fromEntries(new URLSearchParams(location.search));
}

/** "?a=1&b=2" omitiendo valores vacíos (para rutas de la API o la URL). */
export function queryString(params: Params): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && String(v) !== '') p.set(k, String(v));
  const qs = p.toString();
  return qs ? `?${qs}` : '';
}

/** Refleja los filtros en la URL sin recargar. */
export function escribirParams(params: Params): void {
  history.replaceState(null, '', location.pathname + queryString(params));
}

/** 400/409 con detalles → junto a los campos del formulario; el resto → toast. 401 lo redirige api.ts. */
export function manejarError(error: unknown, form?: HTMLFormElement, prefijo = ''): void {
  if (error instanceof ApiError && error.status === 401) return;
  if (form && error instanceof ApiError && (error.status === 400 || error.status === 409)) {
    const sinCampo = mostrarErrores(form, error.detalles, prefijo);
    toast([error.message, ...sinCampo].join(' '), 'error');
    return;
  }
  toast(mensajeDeError(error), 'error');
}

/**
 * Igual que manejarError, pero para formularios cuyos campos se llaman "<prefijo><campo>"
 * (necesario cuando una página tiene varios formularios con campos del mismo nombre, p. ej. "nombre").
 */
export function manejarErrorConPrefijo(error: unknown, form: HTMLFormElement, prefijo: string): void {
  if (error instanceof ApiError && (error.status === 400 || error.status === 409) && error.detalles && typeof error.detalles === 'object') {
    const renombrados: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(error.detalles)) renombrados[prefijo + k] = v;
    manejarError(new ApiError(error.status, error.message, renombrados), form);
    return;
  }
  manejarError(error, form);
}

/** "12,5" → 12.5; vacío → null; texto no numérico → NaN. */
export function numeroONulo(texto: string): number | null {
  const t = texto.trim().replace(',', '.');
  return t === '' ? null : Number(t);
}
