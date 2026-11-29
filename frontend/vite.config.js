import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Minimal Vite configuration for building the React app into dist/
export default defineConfig({
  plugins: [react()],
});

