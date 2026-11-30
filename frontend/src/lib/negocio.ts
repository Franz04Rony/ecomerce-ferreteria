// Datos del negocio.
// TODO: reemplazar por los datos reales del negocio antes de publicar.
export const NOMBRE = 'Ferretería Metálica';
export const WHATSAPP = '51900000000'; // formato internacional sin "+": 51 + 9 dígitos
export const TELEFONO = '900 000 000';
export const DIRECCION = 'Av. Ejemplo 123, Huancayo, Junín';
export const HORARIO = 'Lunes a sábado, 8:00 a. m. a 6:00 p. m.';

/** Enlace de WhatsApp al negocio con un mensaje opcional. */
export const enlaceWhatsApp = (mensaje = ''): string =>
  `https://wa.me/${WHATSAPP}${mensaje ? `?text=${encodeURIComponent(mensaje)}` : ''}`;
