class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
// 後端回傳英文錯誤訊息（API 文件以英文為準），顯示給使用者前翻成中文；對照表沒有的保留原文
const STATUS_ZH = { pending: "待付款", paid: "已付款", shipped: "已出貨", completed: "已完成", cancelled: "已取消" };
const ERROR_ZH = [
  [/^Not enough stock for '(.+)' \(requested (\d+), available (\d+)\)$/, (m, n, r, a) => `「${n}」庫存不足：想購買 ${r} 個，目前只剩 ${a} 個`],
  [/^Wrong code \((\d+) attempts? left\)$/, (m, n) => `驗證碼錯誤，還可以再試 ${n} 次`],
  [/^Code expired\. Please request a new one\.$/, () => "驗證碼已過期，請重新寄送"],
  [/^Too many wrong attempts\. Please request a new code\.$/, () => "驗證碼錯誤次數過多，請重新寄送"],
  [/^Invalid code$/, () => "驗證碼無效，請確認 Email 是否正確"],
  [/^Please wait 60 seconds before requesting another code$/, () => "寄送過於頻繁，請 60 秒後再試"],
  [/^Failed to send email\. Please try again later\.$/, () => "驗證信寄送失敗，請稍後再試"],
  [/^Email already registered$/, () => "這個 Email 已經註冊過了"],
  [/^Email not verified$/, () => "Email 尚未驗證，請先完成驗證"],
  [/^Incorrect email or password$/, () => "帳號或密碼錯誤"],
  [/^Not logged in$/, () => "請先登入"],
  [/^Invalid token$/, () => "登入狀態無效，請重新登入"],
  [/^Token expired$/, () => "登入已過期，請重新登入"],
  [/^User no longer exists$/, () => "此帳號已不存在，請重新登入"],
  [/^Admin only$/, () => "只有管理員可以執行此操作"],
  [/^Nothing to update$/, () => "沒有需要更新的內容"],
  [/^Part not found: \[(.+)\]$/, (m, ids) => `找不到零件（編號 ${ids}）`],
  [/^Part (\d+) not found$/, (m, id) => `找不到零件（編號 ${id}）`],
  [/^Part not found$/, () => "找不到這個零件"],
  [/^Part (\d+) does not fit this vehicle's model$/, (m, id) => `零件（編號 ${id}）不適用這台車的車型`],
  [/^Service type (\d+) not found$/, (m, id) => `找不到保養項目（編號 ${id}）`],
  [/^Service date cannot be in the future$/, () => "保養日期不能晚於今天"],
  [/^Mileage cannot be lower than the last record \((\d+) km\)$/, (m, km) => `里程數不能低於上一次的紀錄（${km} 公里）`],
  [/^Purchase date cannot be in the future$/, () => "購車日期不能晚於今天"],
  [/^Vehicle not found$/, () => "找不到這台車"],
  [/^This vehicle has maintenance records and cannot be deleted$/, () => "這台車有保養紀錄，不能刪除"],
  [/^Motorcycle model (\d+) not found$/, (m, id) => `找不到車型（編號 ${id}）`],
  [/^Motorcycle model not found$/, () => "找不到這個車型"],
  [/^Brand not found$/, () => "找不到這個品牌"],
  [/^Manufacturer not found$/, () => "找不到這個製造商"],
  [/^Category not found$/, () => "找不到這個分類"],
  [/^Order not found$/, () => "找不到這筆訂單"],
  [/^Cannot change status from '(\w+)' to '(\w+)'$/, (m, a, b) => `訂單不能從「${STATUS_ZH[a] || a}」改成「${STATUS_ZH[b] || b}」`],
  [/^Unknown status '(.+)'$/, (m, s) => `不明的訂單狀態：${s}`],
  [/^This part appears in orders or maintenance records\. Set stock to 0 instead\.$/, () => "此零件已有訂單或保養紀錄，無法刪除。請改用編輯將庫存設為 0"],
  [/^Not in favorites$/, () => "這個零件不在收藏中"],
  [/^You have already reviewed this part$/, () => "你已經評論過這個零件了"],
  [/^Rating must be in steps of 0\.5$/, () => "評分必須以 0.5 為單位"],
  // 欄位格式錯誤（FastAPI 422）
  [/^value is not a valid email address/, () => "Email 格式不正確"],
  [/^Field required$/, () => "此欄位必填"],
  [/^String should match pattern/, () => "格式不正確"],
  [/^String should have at least (\d+) characters?$/, (m, n) => `至少需要 ${n} 個字`],
  [/^String should have at most (\d+) characters?$/, (m, n) => `最多 ${n} 個字`],
  [/^Input should be greater than or equal to (\S+)$/, (m, n) => `不能小於 ${n}`],
  [/^Input should be less than or equal to (\S+)$/, (m, n) => `不能大於 ${n}`],
  [/^Input should be a valid integer/, () => "必須是整數"],
  [/^Input should be a valid number/, () => "必須是數字"],
  [/^Input should be a valid date/, () => "日期格式不正確"],
  [/^List should have at least 1 item/, () => "至少需要一項"],
];
const FIELD_ZH = { user_name: "姓名", email: "Email", password: "密碼", phone: "手機號碼", code: "驗證碼", nickname: "暱稱", plate_number: "車牌", purchase_date: "購車日期", model_id: "車型", part_id: "零件", quantity: "數量", items: "品項", rating: "評分", review_text: "評論內容", service_date: "保養日期", mileage: "里程數", cost: "費用", service_type_id: "保養項目", part_name: "零件名稱", price: "價格", image_url: "圖片", stock_quantity: "庫存", order_status: "訂單狀態" };
function translateError(text) {
  const msg = String(text).replace(/^Value error, /, "").trim();
  for (const [re, fn] of ERROR_ZH) { const m = msg.match(re); if (m) return fn(...m); }
  return msg;
}
function errorMessage(data) {
  if (typeof data?.detail === "string") return translateError(data.detail);
  if (Array.isArray(data?.detail)) return data.detail.map(e => {
    const field = [...(e.loc || [])].reverse().find(k => typeof k === "string" && k !== "body");
    const label = FIELD_ZH[field];
    return label ? `${label}：${translateError(e.msg)}` : translateError(e.msg);
  }).join("\n");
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
