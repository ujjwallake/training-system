const { app, BrowserWindow, ipcMain } = require("electron");

function createWindow() {
  const win = new BrowserWindow({
    fullscreen: true,
    autoHideMenuBar: true,
    webPreferences: {
      preload: __dirname + "/preload.js"
    }
  });

  win.loadURL("https://YOUR_RENDER_URL/client");
  ipcMain.on("EXIT_APP", () => app.quit());
}

app.whenReady().then(createWindow);
