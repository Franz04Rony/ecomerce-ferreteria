// Utilidades de formularios: errores por campo y botón deshabilitado durante el envío.

export function limpiarErrores(form: HTMLFormElement): void {
  form.querySelectorAll<HTMLElement>('[id^="error-"]').forEach((e) => {
    e.textContent = '';
  });
  form.querySelectorAll('[aria-invalid]').forEach((c) => c.removeAttribute('aria-invalid'));
}

/**
 * Muestra errores devueltos por el backend junto a cada campo.
 * Devuelve los mensajes que no pudieron asociarse a ningún campo (para mostrarlos aparte).
 */
export function mostrarErrores(form: HTMLFormElement, detalles: unknown, prefijo = ''): string[] {
  limpiarErrores(form);
  const sinCampo: string[] = [];
  if (detalles === null || typeof detalles !== 'object' || Array.isArray(detalles)) return sinCampo;
  let primero: HTMLElement | null = null;
  for (const [clave, valor] of Object.entries(detalles)) {
    if (typeof valor !== 'string') continue;
    const nombre = prefijo && clave.startsWith(prefijo) ? clave.slice(prefijo.length) : clave;
    const campo = form.querySelector<HTMLElement>(`[name="${CSS.escape(nombre)}"]`);
    const caja = form.querySelector<HTMLElement>(`#error-${CSS.escape(nombre)}`);
    if (campo && caja) {
      caja.textContent = valor;
      campo.setAttribute('aria-invalid', 'true');
      primero ??= campo;
    } else {
      sinCampo.push(valor);
    }
  }
  primero?.focus();
  return sinCampo;
}

/** Ejecuta fn deshabilitando el botón mientras dura (evita envíos duplicados). */
export async function conEnvio(boton: HTMLButtonElement, fn: () => Promise<void>): Promise<void> {
  if (boton.disabled) return;
  boton.disabled = true;
  boton.setAttribute('aria-busy', 'true');
  try {
    await fn();
  } finally {
    boton.disabled = false;
    boton.removeAttribute('aria-busy');
  }
}
