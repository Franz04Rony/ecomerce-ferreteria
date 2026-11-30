// Mensajes breves (toast) sobre el contenedor #toasts de LayoutBase.
export type TipoToast = 'exito' | 'error' | 'info';

export function toast(mensaje: string, tipo: TipoToast = 'info', enlace?: { texto: string; href: string }): void {
  const contenedor = document.getElementById('toasts');
  if (!contenedor) return;
  const el = document.createElement('div');
  el.className = `toast toast--${tipo}`;
  const texto = document.createElement('span');
  texto.textContent = mensaje;
  el.append(texto);
  if (enlace) {
    const a = document.createElement('a');
    a.href = enlace.href;
    a.textContent = enlace.texto;
    el.append(' ', a);
  }
  contenedor.append(el);
  setTimeout(() => el.remove(), tipo === 'error' ? 7000 : 4500);
}
