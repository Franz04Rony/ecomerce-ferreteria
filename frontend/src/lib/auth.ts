// Sesión del administrador (cookie de Flask). Solo el panel usa este módulo.
import { api, ApiError } from './api';
import type { Admin } from './tipos';

/** Solo se aceptan rutas internas del panel: evita redirecciones abiertas (?volver=https://malo.com). */
export function rutaRetornoSegura(valor: string | null | undefined): string {
  if (valor && /^\/admin(?:[/?#]|$)/.test(valor) && !valor.includes('\\')) {
    // No volver al login mismo (bucle).
    if (!/^\/admin\/login(?:[/?#]|$)/.test(valor)) return valor;
  }
  return '/admin/';
}

/** Devuelve el admin con sesión o null si no hay (sin redirigir). */
export async function sesionActual(): Promise<Admin | null> {
  try {
    return await api.get<Admin>('/auth/yo');
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) return null;
    throw e;
  }
}

/** Exige sesión: si no hay, redirige al login con ?volver= y no resuelve nunca. */
export async function exigirAdmin(): Promise<Admin> {
  const admin = await sesionActual();
  if (admin) return admin;
  const volver = encodeURIComponent(location.pathname + location.search);
  location.replace(`/admin/login?volver=${volver}`);
  return new Promise<Admin>(() => {});
}

export async function cerrarSesion(): Promise<void> {
  try {
    await api.post('/auth/logout', {});
  } finally {
    location.replace('/admin/login');
  }
}

/** Ejecuta fn cuando LayoutAdmin confirmó la sesión (evento 'admin:listo'), o ya si pasó. */
export function alAdminListo(fn: () => void): void {
  if (document.documentElement.dataset.adminListo === '1') fn();
  else document.addEventListener('admin:listo', () => fn(), { once: true });
}
