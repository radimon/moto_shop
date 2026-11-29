async function loadAdminOrders() {
  const status = $("#status-filter").value;
  const orders = await api(`/admin/orders${status ? `?order_status=${encodeURIComponent(status)}` : ""}`, { auth: true });
  $("#orders").innerHTML = orders.length ? `<section class="panel"><div class="table-responsive"><table class="table"><thead><tr><th>編號／日期</th><th>會員</th><th>狀態</th><th>總金額</th><th>操作</th></tr></thead><tbody>${orders.map(o => `<tr><td><a href="order.html?id=${o.order_id}">#${o.order_id}</a><br><small class="muted">${dateText(o.created_at)}</small></td><td>${esc(o.user_name)}<br><small class="muted">${esc(o.email)}</small></td><td>${statusBadge(o.order_status)}</td><td>${money(o.total_amount)}</td><td><div class="d-flex flex-wrap gap-2"><a class="btn btn-outline-dark btn-sm" href="order.html?id=${o.order_id}">明細</a>${(transitions[o.order_status] || []).map(s => `<button class="btn btn-sm ${s === "cancelled" ? "btn-outline-danger" : "btn-dark"}" type="button" data-order="${o.order_id}" data-status="${s}">${s === "cancelled" ? "取消" : `標記${statuses[s]}`}</button>`).join("")}</div></td></tr>`).join("")}</tbody></table></div></section>` : empty("沒有符合條件的訂單", "admin-orders.html", "查看全部訂單");
  $("#orders").querySelectorAll("[data-status]").forEach(b => b.addEventListener("click", () => {
    if (!confirm(`確定將訂單 #${b.dataset.order} 設為「${statuses[b.dataset.status]}」？`)) return;
    busy(b, async () => {
      await api(`/orders/${b.dataset.order}/status`, { method: "PATCH", auth: true, body: { order_status: b.dataset.status } });
      await loadAdminOrders(); notice("訂單狀態已更新", "success");
    });
  }));
}
if (requireAdmin()) {
  $("#status-filter").innerHTML += Object.entries(statuses).map(([value, label]) => `<option value="${value}">${label}</option>`).join("");
  $("#status-filter").addEventListener("change", () => run(loadAdminOrders)); run(loadAdminOrders);
}
