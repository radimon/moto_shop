let editingPart = null, referencesReady = false;
function editorBody() {
  return { part_name: $("#part-name").value.trim(), price: Number($("#price").value), stock_quantity: Number($("#stock").value), manufacturer_id: Number($("#manufacturer").value), category_id: Number($("#category").value), image_url: $("#image-url").value.trim(), model_ids: [...$("#model-choices").querySelectorAll("input:checked")].map(input => Number(input.value)).sort((a, b) => a - b) };
}
function showEditor(part = null) {
  editingPart = part; $("#editor-title").textContent = part ? `編輯零件 #${part.part_id}` : "新增零件";
  $("#part-form").reset();
  if (part) {
    for (const [id, key] of [["part-name", "part_name"], ["price", "price"], ["stock", "stock_quantity"], ["manufacturer", "manufacturer_id"], ["category", "category_id"], ["image-url", "image_url"]]) $(`#${id}`).value = part[key];
    $("#model-choices").querySelectorAll("input").forEach(input => { input.checked = part.fits_models.some(m => m.model_id === Number(input.value)); });
  }
  $("#save-part").disabled = !referencesReady; $("#editor").hidden = false; $("#part-name").focus();
}
async function loadAdminParts() {
  const parts = await allParts();
  $("#parts").innerHTML = parts.length ? `<section class="panel"><div class="table-responsive"><table class="table"><thead><tr><th>名稱</th><th>分類／製造商</th><th>價格</th><th>庫存</th><th>操作</th></tr></thead><tbody>${parts.map(p => `<tr><td><a href="part.html?id=${p.part_id}">${esc(p.part_name)}</a></td><td>${esc(p.category_name)}<br><small class="muted">${esc(p.manufacturer_name)}</small></td><td>${money(p.price)}</td><td>${p.stock_quantity}</td><td><div class="d-flex gap-2"><button class="btn btn-sm btn-outline-dark" data-edit="${p.part_id}" type="button">編輯</button><button class="btn btn-sm btn-outline-danger" data-delete="${p.part_id}" type="button">刪除</button></div></td></tr>`).join("")}</tbody></table></div></section>` : empty("尚未建立零件", "#part-form", "新增零件");
  $("#parts").querySelectorAll("[data-edit]").forEach(b => b.addEventListener("click", () => busy(b, async () => showEditor(await api(`/parts/${b.dataset.edit}`)))));
  $("#parts").querySelectorAll("[data-delete]").forEach(b => b.addEventListener("click", () => {
    if (!confirm("確定要刪除這項零件？此操作無法復原。")) return;
    busy(b, async () => {
      try { await api(`/parts/${b.dataset.delete}`, { method: "DELETE", auth: true }); }
      catch (err) { if (err.status === 409) throw new Error("此零件已有訂單或保養紀錄，無法刪除。請改用編輯將庫存設為 0。"); throw err; }
      if (editingPart?.part_id === Number(b.dataset.delete)) { editingPart = null; $("#editor").hidden = true; }
      await loadAdminParts(); notice("零件已刪除", "success");
    });
  }));
}
if (requireAdmin()) {
  $("#new-part").disabled = true;
  run(async () => {
    const [categories, manufacturers, brands] = await Promise.all([api("/categories"), api("/manufacturers"), api("/brands")]);
    $("#category").innerHTML = options(categories, "category_id", "category_name"); $("#manufacturer").innerHTML = options(manufacturers, "manufacturer_id", "manufacturer_name");
    const groups = await Promise.all(brands.map(async brand => ({ brand, models: await api(`/brands/${brand.brand_id}/models`) })));
    $("#model-choices").innerHTML = groups.map(g => g.models.map(m => `<div class="form-check"><input class="form-check-input" id="fit-${m.model_id}" type="checkbox" value="${m.model_id}"><label class="form-check-label" for="fit-${m.model_id}">${esc(g.brand.brand_name)} ${esc(m.model_name)}</label></div>`).join("")).join("");
    referencesReady = true; $("#save-part").disabled = false; $("#new-part").disabled = false;
    await loadAdminParts();
  });
  $("#new-part").addEventListener("click", () => showEditor());
  $("#close-editor").addEventListener("click", () => { $("#editor").hidden = true; });
  $("#part-form").addEventListener("submit", event => {
    event.preventDefault(); busy(event.submitter, async () => {
      const body = editorBody();
      if (editingPart) {
        const original = { ...editingPart, model_ids: editingPart.fits_models.map(m => m.model_id).sort((a, b) => a - b) };
        for (const key of Object.keys(body)) if (JSON.stringify(body[key]) === JSON.stringify(original[key])) delete body[key];
      }
      if (!Object.keys(body).length) { notice("資料沒有變更。", "info"); return; }
      await api(editingPart ? `/parts/${editingPart.part_id}` : "/parts", { method: editingPart ? "PUT" : "POST", auth: true, body });
      $("#editor").hidden = true; await loadAdminParts(); notice("零件已儲存", "success");
    });
  });
}
