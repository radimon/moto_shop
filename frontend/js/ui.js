const $ = selector => document.querySelector(selector);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const money = value => `NT$ ${Number(value).toLocaleString("zh-TW")}`;
const params = new URLSearchParams(location.search);
const statuses = { pending: "待付款", paid: "已付款", shipped: "已出貨", completed: "已完成", cancelled: "已取消" };
const transitions = { pending: ["paid", "cancelled"], paid: ["shipped", "cancelled"], shipped: ["completed"], completed: [], cancelled: [] };
function today() { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
function dateText(value) { return esc(String(value || "").replace("T", " ")); }
function statusBadge(status) { return `<span class="status status-${esc(status)}">${esc(statuses[status] || status)}</span>`; }
function notice(message, type = "danger") {
  const box = $("#notice"); box.className = `alert alert-${type}`; box.textContent = message; box.hidden = false;
  box.scrollIntoView({ block: "nearest", behavior: "smooth" });
}
function clearNotice() { $("#notice").hidden = true; }
async function busy(button, action) {
  if (button?.disabled) return;
  if (button) button.disabled = true;
  clearNotice();
  try { return await action(); } catch (err) { notice(err.message); }
  finally { if (button?.isConnected) button.disabled = false; }
}
function run(action) { return Promise.resolve().then(action).catch(err => { notice(err.message); const loading = $("#loading"); if (loading) loading.remove(); }); }
function empty(message, href = "index.html", title = "瀏覽零件") { return `<div class="empty-state"><div class="empty-symbol">＋</div><h2>${esc(message)}</h2><p>從下一步開始，為你的每趟騎乘做好準備。</p><a class="btn btn-outline-dark" href="${esc(href)}">${esc(title)}</a></div>`; }
function options(items, key, label, prompt = "請選擇") { return `<option value="">${esc(prompt)}</option>` + items.map(i => `<option value="${esc(i[key])}">${esc(i[label])}</option>`).join(""); }
function safeImage(url) { if (!url) return ""; try { const u = new URL(url, location.href); return /^https?:$/.test(u.protocol) ? esc(u.href) : ""; } catch { return ""; } }  // 相對路徑（images/parts/1.jpg）以目前頁面為基準解析
function image(part, className = "part-image") {
  // 舊版種子資料仍使用 placehold.co，保留其他自訂圖片網址。
  const id = Number(part.part_id);
  const legacy = /^https?:\/\/placehold\.co\//i.test(part.image_url);
  const url = legacy && Number.isInteger(id) && id >= 1 && id <= 45
    ? `images/parts/${id}.jpg` : part.image_url;
  const sample = /^images\/parts\/\d+\.jpg$/.test(url);
  return `<div class="image-wrap ${className}">
    <span class="image-fallback">MOTO / 零件圖片</span>
    <img src="${safeImage(url)}" alt="${esc(part.part_name)}" loading="lazy">
    ${sample ? '<span class="image-caption">商品示意圖</span>' : ""}
  </div>`;
}
document.addEventListener("error", event => { if (event.target.tagName === "IMG") event.target.hidden = true; }, true);
document.addEventListener("load", event => {
  if (event.target.tagName === "IMG") {
    const fallback = event.target.parentElement.querySelector(".image-fallback");
    if (fallback) fallback.hidden = true;
  }
}, true);
function partCard(part, extra = "") {
  return `<article class="card product-card"><a href="part.html?id=${part.part_id}" aria-label="${esc(part.part_name)}">${image(part)}</a><div class="card-body"><div class="eyebrow">${esc(part.manufacturer_name || "零件收藏")} <span>${esc(part.category_name || "")}</span></div><h2><a href="part.html?id=${part.part_id}">${esc(part.part_name)}</a></h2><div class="d-flex justify-content-between align-items-center mt-auto mb-3"><strong class="price">${money(part.price)}</strong><small class="${part.stock_quantity ? "text-secondary" : "text-danger"}">${part.stock_quantity ? `庫存 ${part.stock_quantity}` : "缺貨"}</small></div><button type="button" class="btn btn-dark w-100" data-add="${part.part_id}" ${part.stock_quantity ? "" : "disabled"}>${part.stock_quantity ? "加入購物車 ＋" : "暫時缺貨"}</button>${extra}</div></article>`;
}
function bindAdd(container, parts) {
  container.querySelectorAll("[data-add]").forEach(button => button.addEventListener("click", () => busy(button, () => {
    addToCart(parts.find(p => p.part_id === Number(button.dataset.add))); notice("已加入購物車", "success");
  })));
}
async function allParts(query = {}) {
  let page = 1, result = [], response;
  do { response = await api(`/parts?${new URLSearchParams({ ...query, page, page_size: 100 })}`); result.push(...response.items); page++; } while (result.length < response.total && response.items.length);
  return result;
}
async function bindBrands(brandSelect, modelSelect, brands) {
  brandSelect.innerHTML = options(brands, "brand_id", "brand_name", "全部品牌");
  let version = 0;
  brandSelect.addEventListener("change", () => run(async () => {
    const current = ++version, brand = brandSelect.value;
    modelSelect.innerHTML = options([], "model_id", "model_name", "請先選擇品牌"); modelSelect.disabled = true;
    if (!brand) return;
    const models = await api(`/brands/${brand}/models`);
    if (current !== version) return;
    modelSelect.innerHTML = options(models, "model_id", "model_name", "請選擇車型"); modelSelect.disabled = false;
  }));
}

// ---------- 即時同步：短輪詢 ----------
// 每隔 ms 毫秒在背景重新呼叫 load()。分頁切到背景時暫停、回到前景立刻更新一次；
// 上一次還沒完成就不會重複發送；離開頁面時 clearInterval，避免計時器殘留。
function startPolling(load, ms = 5000) {
  let running = false;
  const tag = document.createElement("small");
  tag.className = "live-indicator";
  tag.textContent = `● 每 ${ms / 1000} 秒自動更新`;
  const anchor = $("#refresh") || $("#status-filter");
  if (anchor) anchor.insertAdjacentElement("afterend", tag);
  const tick = async () => {
    if (document.hidden || running) return;
    running = true;
    try {
      await load();
      tag.title = `最後更新 ${new Date().toLocaleTimeString()}`;
    } catch (err) {
      console.warn("自動更新失敗", err);
    } finally {
      running = false;
    }
  };
  const timer = setInterval(tick, ms);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });
  window.addEventListener("pagehide", () => clearInterval(timer));
  return timer;
}

// 比對前後兩次的訂單狀態，回傳有變化的訂單與新出現的訂單
function orderChanges(previous, orders) {
  if (!previous) return { changed: [], added: [] };
  return {
    changed: orders.filter(o => previous[o.order_id] && previous[o.order_id] !== o.order_status),
    added: orders.filter(o => !(o.order_id in previous)),
  };
}
function statusMap(orders) { return Object.fromEntries(orders.map(o => [o.order_id, o.order_status])); }
function flashRows(ids) {
  ids.forEach(id => document.querySelectorAll(`[data-row="${id}"]`).forEach(el => {
    el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
  }));
}
