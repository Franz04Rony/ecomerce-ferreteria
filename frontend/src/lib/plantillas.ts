// HTML para listados generados en el navegador. TODO dato dinámico pasa por escaparHtml().
import { escaparHtml as e, soles, fecha } from './formato';
import { ETIQUETA_ESTADO, FLUJO_NORMAL } from './estados';
import type { Categoria, EstadoPedido, EventoEstado, ProductoResumen } from './tipos';

export const IMAGEN_VACIA = '/img/sin-foto.svg';

/** Solo permite rutas locales (/uploads/...) o http(s); evita esquemas peligrosos en src. */
export function urlImagen(url: string | null | undefined): string {
  if (url && ((url.startsWith('/') && !url.startsWith('//')) || /^https?:\/\//.test(url))) return url;
  return IMAGEN_VACIA;
}

export function htmlBadgeStock(stock: number, stockMinimo: number): string {
  if (stock <= 0) return '<span class="badge badge--gris">Agotado (se puede cotizar)</span>';
  if (stock <= stockMinimo) return '<span class="badge badge--alerta">Últimas unidades</span>';
  return '<span class="badge badge--exito">Disponible</span>';
}

export function htmlTarjetaProducto(p: ProductoResumen): string {
  return `<li class="tarjeta-producto">
    <a class="tarjeta-producto__enlace" href="/producto?id=${p.id_producto}">
      <img class="tarjeta-producto__imagen" src="${e(urlImagen(p.imagen))}" alt="" loading="lazy" width="300" height="300" />
      <span class="tarjeta-producto__codigo">${e(p.codigo)}</span>
      <span class="tarjeta-producto__nombre">${e(p.nombre)}</span>
    </a>
    <p class="tarjeta-producto__precio"><small>Desde</small> ${soles(p.precio_desde)} <small>/ ${e(p.presentacion_desde)}</small></p>
    ${htmlBadgeStock(p.stock, p.stock_minimo)}
  </li>`;
}

export function htmlTarjetaCategoria(c: Categoria): string {
  const n = c.total_productos;
  return `<li>
    <a class="tarjeta-categoria" href="/catalogo?categoria=${encodeURIComponent(c.slug)}">
      <img src="${e(urlImagen(c.imagen))}" alt="" loading="lazy" width="64" height="64" />
      <span class="tarjeta-categoria__nombre">${e(c.nombre)}</span>
      <span class="tarjeta-categoria__total">${n} ${n === 1 ? 'producto' : 'productos'}</span>
    </a>
  </li>`;
}

export function htmlPaginacion(pagina: number, total: number, porPagina: number): string {
  const paginas = Math.max(1, Math.ceil(total / porPagina));
  if (paginas <= 1) return '';
  return `<nav class="paginacion" aria-label="Paginación">
    <button type="button" class="boton boton--secundario" data-pagina="${pagina - 1}" ${pagina <= 1 ? 'disabled' : ''}>Anterior</button>
    <span>Página ${pagina} de ${paginas}</span>
    <button type="button" class="boton boton--secundario" data-pagina="${pagina + 1}" ${pagina >= paginas ? 'disabled' : ''}>Siguiente</button>
  </nav>`;
}

export function htmlBadgeEstado(estado: EstadoPedido): string {
  const clase =
    estado === 'cancelado' || estado === 'rechazado'
      ? 'error'
      : estado === 'entregado'
        ? 'exito'
        : estado === 'pendiente'
          ? 'alerta'
          : 'info';
  return `<span class="badge badge--${clase}">${e(ETIQUETA_ESTADO[estado] ?? estado)}</span>`;
}

/** Línea de tiempo: pasos del flujo normal con los eventos reales del historial (cancelado/rechazado en rojo). */
export function htmlLineaTiempo(historial: EventoEstado[], estadoActual: EstadoPedido): string {
  const porEstado = new Map<EstadoPedido, EventoEstado>();
  for (const ev of historial) porEstado.set(ev.estado, ev);
  const negativo = estadoActual === 'cancelado' || estadoActual === 'rechazado';

  let pasos: EstadoPedido[];
  if (negativo) {
    pasos = [...FLUJO_NORMAL.filter((s) => porEstado.has(s)), estadoActual];
  } else {
    pasos = [...FLUJO_NORMAL];
  }

  const items = pasos.map((s) => {
    const ev = porEstado.get(s);
    const actual = s === estadoActual;
    const clases = ['linea-tiempo__paso'];
    if (ev) clases.push('linea-tiempo__paso--hecho');
    if (actual) clases.push('linea-tiempo__paso--actual');
    if (negativo && actual) clases.push('linea-tiempo__paso--negativo');
    return `<li class="${clases.join(' ')}"${actual ? ' aria-current="step"' : ''}>
      <strong>${e(ETIQUETA_ESTADO[s])}</strong>
      ${ev ? `<span class="linea-tiempo__fecha">${e(fecha(ev.fecha))}</span>` : ''}
      ${ev?.comentario ? `<span class="linea-tiempo__comentario">${e(ev.comentario)}</span>` : ''}
    </li>`;
  });
  return `<ol class="linea-tiempo">${items.join('')}</ol>`;
}
