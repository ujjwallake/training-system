const { ipcRenderer } = require("electron");
window.exitApp = () => ipcRenderer.send("EXIT_APP");
