import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import electron from 'vite-plugin-electron/simple'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    electron({
      main: {
        // Electron 主进程入口文件
        entry: 'electron/main.ts',
      },
      preload: {
        // 预加载脚本（可选）
        input: 'electron/preload.ts',
      },
      // 渲染进程配置
      renderer: {},
    }),
  ],
  // 开发服务器配置
  server: {
    port: 5173,
  },
  // 构建配置
  build: {
    outDir: 'dist',
  },
})
