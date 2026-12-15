function guideToVehicleForm() {
  const brand = $("#brand");
  const panel = $("#vehicle-panel");
  panel.classList.add("guiding");
  $("#brand-guide").hidden = false;
  brand.setAttribute("aria-describedby", "brand-guide");
  brand.focus({ preventScroll: true });

  const bounds = brand.getBoundingClientRect();
  if (panel.getBoundingClientRect().top < 0 || bounds.bottom + 12 > window.innerHeight) {
    panel.scrollIntoView({
      block: "start",
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
    });
  }
}

function endVehicleGuide() {
  $("#vehicle-panel").classList.remove("guiding");
  $("#brand-guide").hidden = true;
  $("#brand").removeAttribute("aria-describedby");
}

async function loadVehicles() {
  const vehicles = await api("/vehicles", { auth: true });
  $("#vehicles").innerHTML = vehicles.length ? vehicles.map(v => `<article class="panel vehicle-card"><div class="eyebrow">${esc(v.brand_name)} ／ ${esc(v.released_yr)}</div><h2>${esc(v.nickname || v.model_name)}</h2><p>${esc(v.model_name)}</p><p class="muted mb-1">車牌：${esc(v.plate_number || "未填寫")}</p><p class="muted">購買日期：${dateText(v.purchase_date)}</p><div class="actions"><a class="btn btn-dark btn-sm" href="index.html?model_id=${v.model_id}">看適用零件 ↗</a><a class="btn btn-outline-dark btn-sm" href="maintenance.html?vehicle_id=${v.vehicle_id}">保養紀錄</a><button class="btn btn-outline-danger btn-sm" type="button" data-delete="${v.vehicle_id}">刪除車輛</button></div></article>`).join("") : "";
  if (!vehicles.length) {
    $("#vehicles").append($("#empty-garage").content.cloneNode(true));
    $("#vehicles button").addEventListener("click", guideToVehicleForm);
  }
  $("#vehicles").querySelectorAll("[data-delete]").forEach(b => b.addEventListener("click", () => {
    if (!confirm("確定要刪除這台愛車？")) return;
    busy(b, async () => {
      try { await api(`/vehicles/${b.dataset.delete}`, { method: "DELETE", auth: true }); }
      catch (err) { if (err.status === 409) throw new Error("這台車有保養紀錄，不能刪除。"); throw err; }
      await loadVehicles(); notice("已刪除車輛", "success");
    });
  }));
}
if (requireLogin()) {
  $("#purchase-date").max = today();
  $("#brand").addEventListener("change", endVehicleGuide);
  $("#brand").addEventListener("blur", endVehicleGuide);
  run(async () => {
    await bindBrands($("#brand"), $("#model"), await api("/brands"));
    $("#brand").options[0].textContent = "請選擇品牌";
    $("#vehicle-submit").disabled = false;
  });
  run(loadVehicles);
  $("#vehicle-form").addEventListener("submit", event => {
    event.preventDefault(); busy(event.submitter, async () => {
      await api("/vehicles", { method: "POST", auth: true, body: { model_id: Number($("#model").value), nickname: $("#nickname").value.trim() || null, plate_number: $("#plate").value.trim() || null, purchase_date: $("#purchase-date").value } });
      $("#vehicle-form").reset(); $("#model").disabled = true; await loadVehicles(); notice("愛車已加入車庫", "success");
    });
  });
}
