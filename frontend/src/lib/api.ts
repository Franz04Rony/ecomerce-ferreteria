// Única puerta de entrada a la API. Ninguna página debe usar fetch() directamente.

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    mensaje: string,
    public readonly detalles?: unknown,
  ) {
    super(mensaje);
    this.name = 'ApiError';
  }
}

/** Errores de campo devueltos por el backend: { "cliente.telefono": "mensaje" } */
export type ErroresCampo = Record<string, string>;

async function solicitar<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const esFormData = opciones.body instanceof FormData;
  let respuesta: Response;
  try {
    respuesta = await fetch(`/api${ruta}`, {
      credentials: 'same-origin',
      ...opciones,
      headers: {
        Accept: 'application/json',
        // Con FormData el navegador pone el Content-Type (con el boundary).
        ...(opciones.body && !esFormData ? { 'Content-Type': 'application/json' } : {}),
        ...opciones.headers,
      },
    });
  } catch {
    throw new ApiError(0, 'No se pudo conectar con el servidor. Revisa tu conexión.');
  }

  const datos: unknown = await respuesta.json().catch(() => null);

  if (!respuesta.ok) {
    // Sesión vencida en el panel: volver al login recordando la página (no aplica al login mismo).
    if (respuesta.status === 401 && ruta.startsWith('/admin/')) {
      const volver = encodeURIComponent(location.pathname + location.search);
      location.replace(`/admin/login?volver=${volver}`);
    }
    const cuerpo = (datos ?? {}) as { error?: string; detalles?: unknown };
    throw new ApiError(respuesta.status, cuerpo.error ?? 'Ocurrió un error inesperado.', cuerpo.detalles);
  }

  return datos as T;
}

export const api = {
  get: <T>(ruta: string) => solicitar<T>(ruta),
  post: <T>(ruta: string, cuerpo: unknown) =>
    solicitar<T>(ruta, { method: 'POST', body: JSON.stringify(cuerpo) }),
  put: <T>(ruta: string, cuerpo: unknown) =>
    solicitar<T>(ruta, { method: 'PUT', body: JSON.stringify(cuerpo) }),
  patch: <T>(ruta: string, cuerpo: unknown) =>
    solicitar<T>(ruta, { method: 'PATCH', body: JSON.stringify(cuerpo) }),
  delete: <T>(ruta: string) => solicitar<T>(ruta, { method: 'DELETE' }),
  subir: <T>(ruta: string, formData: FormData) => solicitar<T>(ruta, { method: 'POST', body: formData }),
};

/** Mensaje legible para mostrar al usuario a partir de cualquier error. */
export function mensajeDeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 429) return 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.';
    if (error.status === 503) return 'El servicio no está disponible por ahora. Inténtalo en unos minutos.';
    return error.message;
  }
  return 'Ocurrió un error inesperado.';
}
