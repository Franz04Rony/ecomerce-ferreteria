// Confirmación en <dialog id="modal-confirmar"> (componente Modal.astro).
export function confirmar(mensaje: string, textoConfirmar = 'Confirmar'): Promise<boolean> {
  const dialogo = document.getElementById('modal-confirmar') as HTMLDialogElement | null;
  if (!dialogo) return Promise.resolve(window.confirm(mensaje));
  const texto = dialogo.querySelector<HTMLElement>('[data-modal-mensaje]')!;
  const aceptar = dialogo.querySelector<HTMLButtonElement>('[data-modal-aceptar]')!;
  texto.textContent = mensaje;
  aceptar.textContent = textoConfirmar;

  return new Promise((resolver) => {
    const alCerrar = () => {
      dialogo.removeEventListener('close', alCerrar);
      resolver(dialogo.returnValue === 'si');
    };
    dialogo.returnValue = 'no';
    dialogo.addEventListener('close', alCerrar);
    dialogo.showModal();
  });
}
