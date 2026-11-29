class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
function errorMessage(data) {
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) return data.detail.map(e => e.msg.replace(/^Value error, /, "")).join("\n");
  return "發生錯誤，請稍後再試";
}
async function api(path, { method = "GET", body, auth = false } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth) {
    const token = localStorage.getItem("token");
    if (!token) { redirectLogin(); throw new ApiError(401, "請先登入"); }
    headers.Authorization = `Bearer ${token}`;
  }
  let res;
  try {
    res = await fetch(API_BASE + path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch { throw new ApiError(0, "無法連線到伺服器，請確認後端已啟動，再重新整理頁面。"); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && auth) {
      localStorage.removeItem("token"); localStorage.removeItem("user"); redirectLogin();
    }
    throw new ApiError(res.status, errorMessage(data));
  }
  return data;
}
