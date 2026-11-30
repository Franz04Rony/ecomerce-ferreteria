// @ts-check
import { defineConfig } from 'astro/config';

// https://docs.astro.build/en/reference/configuration-reference/
export default defineConfig({
  // Sitio 100 % estático: `npm run build` genera HTML/CSS/JS en dist/ y Flask lo sirve.
  output: 'static',

  server: {
    port: 4321,
  },

  vite: {
    server: {
      // En desarrollo, Astro corre en :4321 y Flask en :5000.
      // El proxy hace que el frontend llame a "/api/..." como si fuera el mismo servidor
      // (igual que en producción), así no hay CORS y la cookie de sesión del admin funciona.
      proxy: {
        '/api': 'http://localhost:5000',
        '/uploads': 'http://localhost:5000',
      },
    },
  },
});
