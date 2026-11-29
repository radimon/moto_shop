let page = 1, requestVersion = 0;
let modelId = params.get("model_id") || "";
async function loadParts() {
  const version = ++requestVersion;
  const query = new URLSearchParams({ page, page_size: 12 });
  for (const [key, value] of Object.entries({ model_id: modelId, category_id: $("#category").value, manufacturer_id: $("#manufacturer").value, keyword: $("#keyword").value.trim() })) if (value) query.set(key, value);
  $("#products").innerHTML = '<p class="loading">正在載入零件…</p>';
  $("#pagination").innerHTML = "";
  try {
    const data = await api(`/parts?${query}`);
    if (version !== requestVersion) return;
    const url = new URL(location.href); url.search = query; history.replaceState(null, "", url);
    $("#result-count").textContent = `${modelId ? "已套用車型篩選 · " : ""}共 ${data.total} 項零件`;
    $("#products").innerHTML = data.items.length ? data.items.map(p => partCard(p)).join("") : empty("找不到符合條件的零件", "index.html", "清除篩選");
    bindAdd($("#products"), data.items);
    const totalPages = Math.ceil(data.total / data.page_size);
    const pages = [...new Set([1, ...Array.from({ length: 5 }, (_, i) => page - 2 + i), totalPages])].filter(n => n >= 1 && n <= totalPages).sort((a, b) => a - b);
    $("#pagination").innerHTML = pages.map(n => `<li class="page-item ${n === page ? "active" : ""}"><button class="page-link" type="button" data-page="${n}" ${n === page ? 'aria-current="page"' : ""}>${n}</button></li>`).join("");
    $("#pagination").querySelectorAll("button").forEach(b => b.addEventListener("click", () => { page = Number(b.dataset.page); run(loadParts); }));
  } catch (err) { if (version === requestVersion) { $("#products").innerHTML = ""; $("#result-count").textContent = "載入失敗"; throw err; } }
}
$("#filters").addEventListener("submit", event => { event.preventDefault(); page = 1; clearNotice(); run(loadParts); });
$("#model").addEventListener("change", () => { modelId = $("#model").value; $("#my-vehicle").value = ""; });
$("#brand").addEventListener("change", () => { modelId = ""; $("#my-vehicle").value = ""; });
$("#my-vehicle").addEventListener("change", () => {
  modelId = $("#my-vehicle").value; $("#brand").value = "";
  $("#model").innerHTML = options([], "model_id", "model_name", "由我的愛車篩選"); $("#model").disabled = true;
  page = 1; clearNotice(); run(loadParts);
});
$("#reset").addEventListener("click", () => { location.href = "index.html"; });
run(async () => {
  const [brands, categories, manufacturers] = await Promise.all([api("/brands"), api("/categories"), api("/manufacturers")]);
  await bindBrands($("#brand"), $("#model"), brands);
  $("#category").innerHTML = options(categories, "category_id", "category_name", "全部分類");
  $("#manufacturer").innerHTML = options(manufacturers, "manufacturer_id", "manufacturer_name", "全部製造商");
  $("#category").value = params.get("category_id") || ""; $("#manufacturer").value = params.get("manufacturer_id") || ""; $("#keyword").value = params.get("keyword") || "";
  page = Math.max(1, Math.floor(Number(params.get("page"))) || 1);
  if (modelId) {
    const modelGroups = await Promise.all(brands.map(async b => ({ brand: b, models: await api(`/brands/${b.brand_id}/models`) })));
    const match = modelGroups.find(g => g.models.some(m => String(m.model_id) === modelId));
    if (match) { $("#brand").value = match.brand.brand_id; $("#model").innerHTML = options(match.models, "model_id", "model_name", "全部車型"); $("#model").disabled = false; $("#model").value = modelId; }
  }
  await loadParts();
});
if (isLoggedIn()) run(async () => {
  const vehicles = await api("/vehicles", { auth: true });
  $("#my-vehicle").innerHTML = '<option value="">全部車型</option>' + vehicles.map(v => `<option value="${v.model_id}">${esc(v.nickname || v.model_name)} · ${esc(v.brand_name)} ${esc(v.model_name)}</option>`).join("");
  $("#my-vehicle").disabled = !vehicles.length;
  if (vehicles.some(v => String(v.model_id) === modelId)) $("#my-vehicle").value = modelId;
  if (!vehicles.length) $("#vehicle-help").textContent = "車庫還沒有愛車，先新增一台吧！";
});
else { $("#my-vehicle").hidden = true; $("#guest-garage").hidden = false; $("#vehicle-help").textContent = "登入並新增愛車，即可找到專屬適用零件。"; }
