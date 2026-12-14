import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// Docker bind mounts (macOS/Windows) do not deliver file-change events, so the compose file enables polling.
const usePolling = (globalThis as any).process?.env?.CHOKIDAR_USEPOLLING === 'true';
export default defineConfig({plugins:[react()],server:{port:5173,watch:usePolling?{usePolling:true}:undefined}});
