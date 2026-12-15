// 前端由後端（http://...:8000）或 Cloudflare Tunnel 網址提供時，API 就在同一個網址的 /api 底下。
// 用 python -m http.server 5500 單獨開前端時，API 在同一台主機的 8000 port。
const API_BASE = location.port === "5500"
  ? `http://${location.hostname}:8000/api`
  : "/api";
