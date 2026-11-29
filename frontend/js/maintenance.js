let serviceTypes = [], compatibleParts = [], rowNumber = 0;
const vehicleId = Number(params.get("vehicle_id"));
async function loadRecords() {
  const records = await api(`/vehicles/${vehicleId}/maintenance`, { auth: true });
  const mileage = records.reduce((n, r) => Math.max(n, r.mileage), 0);
  $("#mileage").min = mileage; $("#mileage-help").textContent = `目前紀錄最高里程 ${mileage.toLocaleString()} 公里，不可低於此數值。`;
  $("#records").innerHTML = records.length ? records.map(r => `<article class="panel"><div class="d-flex justify-content-between flex-wrap gap-2"><h2>${dateText(r.service_date)} ／ ${Number(r.mileage).toLocaleString()} 公里</h2><strong>${money(r.total_price)}</strong></div>${r.items.map(i => `<div class="record-item d-flex justify-content-between gap-3"><span>${esc(i.service_name)} · ${esc(i.part_name)}</span><strong>${money(i.cost)}</strong></div>`).join("")}</article>`).join("") : empty("尚無保養紀錄", "#maintenance-form", "記錄第一次保養");
}
function addMaintenanceRow() {
  const id = ++rowNumber, row = document.createElement("div"); row.className = "maintenance-row";
  row.innerHTML = `<div><label class="form-label" for="service-${id}">保養項目</label><select id="service-${id}" class="form-select" data-service required>${options(serviceTypes, "service_type_id", "service_name")}</select></div><div><label class="form-label" for="part-${id}">適用零件</label><select id="part-${id}" class="form-select" data-part required>${options(compatibleParts, "part_id", "part_name")}</select></div><div><label class="form-label" for="cost-${id}">費用（NT$）</label><input id="cost-${id}" class="form-control" data-cost required type="number" min="0" step="1"></div><button type="button" class="btn btn-outline-danger" aria-label="移除此筆明細">移除</button>`;
  row.querySelector("button").addEventListener("click", () => { if ($("#maintenance-items").children.length === 1) { notice("至少保留一筆保養明細。"); return; } row.remove(); });
  $("#maintenance-items").append(row);
}
if (requireLogin()) run(async () => {
  if (!Number.isInteger(vehicleId) || vehicleId < 1) throw new Error("請從我的車庫選擇要查看的車輛。");
  const vehicles = await api("/vehicles", { auth: true }), vehicle = vehicles.find(v => v.vehicle_id === vehicleId);
  if (!vehicle) throw new Error("找不到這台愛車，請返回我的車庫。");
  $("#vehicle-title").textContent = `${vehicle.nickname || vehicle.model_name}・保養紀錄`;
  [serviceTypes, compatibleParts] = await Promise.all([api("/service-types"), allParts({ model_id: vehicle.model_id })]);
  $("#service-date").max = today(); $("#service-date").value = today();
  await loadRecords();
  if (!compatibleParts.length || !serviceTypes.length) { notice("目前沒有可使用的適用零件或保養項目，請聯絡管理員。", "warning"); return; }
  addMaintenanceRow(); $("#add-item").disabled = false; $("#save-maintenance").disabled = false;
  $("#add-item").addEventListener("click", addMaintenanceRow);
  $("#maintenance-form").addEventListener("submit", event => {
    event.preventDefault(); busy(event.submitter, async () => {
      const items = [...$("#maintenance-items").children].map(row => ({ service_type_id: Number(row.querySelector("[data-service]").value), part_id: Number(row.querySelector("[data-part]").value), cost: Number(row.querySelector("[data-cost]").value) }));
      await api(`/vehicles/${vehicleId}/maintenance`, { method: "POST", auth: true, body: { service_date: $("#service-date").value, mileage: Number($("#mileage").value), items } });
      $("#maintenance-items").innerHTML = ""; addMaintenanceRow(); await loadRecords(); notice("保養紀錄已儲存", "success");
    });
  });
});
