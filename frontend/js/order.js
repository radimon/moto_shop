async function loadOrder() {
  const id = Number(params.get("id"));
  if (!Number.isInteger(id) || id < 1) throw new Error("請提供有效的訂單編號。");
  const o = await api(`/orders/${id}`, { auth: true });
  $("#order").innerHTML = `<section class="panel"><div class="d-flex justify-content-between flex-wrap gap-3 mb-4"><div><h2>訂單 #${o.order_id}</h2><p class="muted mb-0">${dateText(o.created_at)} · ${esc(o.user_name)}</p></div>${statusBadge(o.order_status)}</div><div class="table-responsive"><table class="table"><thead><tr><th>零件</th><th>下單時單價</th><th>數量</th><th>小計</th></tr></thead><tbody>${o.items.map(i => `<tr><td><a href="part.html?id=${i.part_id}">${esc(i.part_name)}</a></td><td>${money(i.unit_price)}</td><td>${i.quantity}</td><td>${money(i.subtotal)}</td></tr>`).join("")}</tbody></table></div><p class="text-end mt-3">訂單總金額 <strong class="price ms-3">${money(o.total_amount)}</strong></p><p class="form-text">單價為下單當時的價格。</p><div id="status-actions" class="d-flex flex-wrap gap-2"></div></section><a href="${isAdmin() ? "admin-orders.html" : "orders.html"}">← 返回訂單列表</a>`;
  if (isAdmin()) {
    $("#status-actions").innerHTML = (transitions[o.order_status] || []).map(s => `<button type="button" class="btn ${s === "cancelled" ? "btn-outline-danger" : "btn-dark"}" data-status="${s}">${s === "cancelled" ? "取消訂單" : `標記${statuses[s]}`}</button>`).join("");
    $("#status-actions").querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
      if (!confirm(`確定將訂單 #${id} 設為「${statuses[b.dataset.status]}」？`)) return;
      busy(b, async () => {
        await api(`/orders/${id}/status`, { method: "PATCH", auth: true, body: { order_status: b.dataset.status } });
        await loadOrder(); notice("訂單狀態已更新", "success");
      });
    }));
  }
}
if (requireLogin()) { run(loadOrder); $("#refresh").addEventListener("click", event => busy(event.currentTarget, loadOrder)); }
