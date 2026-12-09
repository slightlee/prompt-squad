import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const host = '127.0.0.1';
const port = 1420;
const debug = process.env.TAURI_ENV_DEBUG === 'true';

export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    host,
    port,
    strictPort: true,
    watch: {
      ignored: ['**/src-tauri/**'],
    },
    hmr: {
      protocol: 'ws',
      host,
      port,
    },
  },
  envPrefix: ['VITE_', 'TAURI_ENV_'],
  build: {
    target: 'chrome105',
    minify: debug ? false : 'esbuild',
    sourcemap: debug,
  },
});
