'use strict';
/* KryptoPortfel – aplikacja desktopowa (Electron).
   Uruchamia wbudowany serwer (konta, synchronizacja, Binance) na 127.0.0.1 i pokazuje aplikację we własnym oknie. */
const { app, BrowserWindow, Menu, shell, dialog, nativeImage } = require('electron');
const path = require('path');
const fs = require('fs');

const WEB = app.isPackaged ? path.join(process.resourcesPath, 'web') : path.join(__dirname, '..');
// Stały port = stały adres = dane przeglądarki (w tym zaszyfrowany portfel) zawsze w tym samym miejscu.
const PORTS = [47816, 47817, 47818, 47819, 47820];
let win = null;
let splash = null;
let origin = null;

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (!win) return;
    if (win.isMinimized()) win.restore();
    win.show();
    win.focus();
  });
  app.whenReady().then(start);
}

function listen(server, port) {
  return new Promise((resolve, reject) => {
    const onErr = (e) => { server.off('listening', onOk); reject(e); };
    const onOk = () => { server.off('error', onErr); resolve(port); };
    server.once('error', onErr);
    server.once('listening', onOk);
    server.listen(port, '127.0.0.1');
  });
}

async function startServer() {
  const dataDir = path.join(app.getPath('userData'), 'data');
  fs.mkdirSync(dataDir, { recursive: true });
  process.env.KP_DATA_DIR = dataDir;
  const server = require(path.join(WEB, 'server', 'index.js'));
  for (const port of PORTS) {
    try { return await listen(server, port); } catch (e) { if (e.code !== 'EADDRINUSE') throw e; }
  }
  throw new Error(`Porty ${PORTS[0]}–${PORTS[PORTS.length - 1]} są zajęte przez inny program.`);
}

const icon = () => nativeImage.createFromPath(path.join(WEB, 'icons', 'icon-512.png'));

function showSplash() {
  splash = new BrowserWindow({
    width: 420, height: 260, frame: false, resizable: false, movable: true, show: false, center: true,
    backgroundColor: '#0b1020', icon: icon(), skipTaskbar: false,
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false },
  });
  splash.loadFile(path.join(__dirname, 'splash.html'), { query: { v: app.getVersion() } });
  splash.once('ready-to-show', () => splash && splash.show());
}

async function start() {
  Menu.setApplicationMenu(null);
  showSplash();
  let port;
  try {
    port = await startServer();
  } catch (e) {
    dialog.showErrorBox('KryptoPortfel', 'Nie udało się uruchomić aplikacji:\n\n' + e.message);
    app.quit();
    return;
  }
  origin = `http://127.0.0.1:${port}`;
  createWindow();
}

function createWindow() {
  win = new BrowserWindow({
    width: 1360, height: 880, minWidth: 380, minHeight: 600, show: false,
    title: 'KryptoPortfel', backgroundColor: '#0b1020', icon: icon(), autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: false },
  });

  // Linki zewnętrzne (eksploratory, Binance, faucety) – w domyślnej przeglądarce.
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e, url) => {
    if (!url.startsWith(origin)) {
      e.preventDefault();
      if (/^https?:\/\//i.test(url)) shell.openExternal(url);
    }
  });
  win.webContents.on('before-input-event', (e, input) => {
    if (input.type !== 'keyDown') return;
    if (input.key === 'F5' || ((input.control || input.meta) && input.key.toLowerCase() === 'r')) { win.webContents.reload(); e.preventDefault(); }
    if (input.key === 'F11') { win.setFullScreen(!win.isFullScreen()); e.preventDefault(); }
    if (input.key === 'F12' || ((input.control || input.meta) && input.shift && input.key.toLowerCase() === 'i')) { win.webContents.toggleDevTools(); e.preventDefault(); }
  });
  win.webContents.on('render-process-gone', () => {
    dialog.showMessageBox(win, { type: 'warning', message: 'Okno aplikacji uległo awarii. Wczytuję ponownie.' }).then(() => win.webContents.reload());
  });

  win.once('ready-to-show', () => {
    win.show();
    if (splash) { splash.destroy(); splash = null; }
  });
  win.on('closed', () => { win = null; });
  win.loadURL(origin + '/?desktop=1');
}

app.on('window-all-closed', () => app.quit());
app.on('web-contents-created', (_e, contents) => {
  contents.on('will-attach-webview', (e) => e.preventDefault());
});
