// src/main/main.ts
import { app, BrowserWindow } from 'electron';
import path from 'path';

// 创建窗口函数
function createWindow() {
  const mainWindow = new BrowserWindow({
    width: 800,
    height: 600,
    webPreferences: {
      // 允许渲染进程使用 Node.js API（按需开启）
      nodeIntegration: true,
      contextIsolation: false,
    },
  });

  // 加载 Vite 开发服务器的页面（开发环境）
  if (process.env.NODE_ENV === 'development') {
    mainWindow.loadURL('http://localhost:5173/');
    // 打开开发者工具
    mainWindow.webContents.openDevTools();
  } else {
    // 加载打包后的静态页面（生产环境）
    mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
  }
}

// Electron 应用就绪后创建窗口
app.whenReady().then(createWindow);

// 关闭所有窗口后退出应用（macOS 除外）
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});