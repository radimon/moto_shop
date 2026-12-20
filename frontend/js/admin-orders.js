let knownAdminStatus = null;   // 上一次看到的訂單狀態，用來偵測新訂單

async function loadAdminOrders() {
  const status = $("#status-filter").value;
  const orders = await api(`/admin/orders${status ? `?order_status=${encodeURIComponent(status)}` : ""}`, { auth: true });
  const { changed, added } = orderChanges(knownAdminStatus, orders);
  knownAdminStatus = statusMap(orders);
  $("#orders").innerHTML = orders.length ? `<section class="panel"><div class="table-responsive"><table class="table"><thead><tr><th>編號／日期</th><th>會員</th><th>狀態</th><th>總金額</th><th>操作</th></tr></thead><tbody>${orders.map(o => `<tr data-row="${o.order_id}"><td><a href="order.html?id=${o.order_id}">#${o.order_id}</a><br><small class="muted">${dateText(o.created_at)}</small></td><td>${esc(o.user_name)}<br><small class="muted">${esc(o.email)}</small></td><td>${statusBadge(o.order_status)}</td><td>${money(o.total_amount)}</td><td><div class="d-flex flex-wrap gap-2"><a class="btn btn-outline-dark btn-sm" href="order.html?id=${o.order_id}">明細</a>${(transitions[o.order_status] || []).map(s => `<button class="btn btn-sm ${s === "cancelled" ? "btn-outline-danger" : "btn-dark"}" type="button" data-order="${o.order_id}" data-status="${s}">${s === "cancelled" ? "取消" : `標記${statuses[s]}`}</button>`).join("")}</div></td></tr>`).join("")}</tbody></table></div></section>` : empty("沒有符合條件的訂單", "admin-orders.html", "查看全部訂單");
  if (added.length || changed.length) {
    flashRows([...added, ...changed].map(o => o.order_id));
    const msg = [];
    if (added.length) msg.push(`有 ${added.length} 筆新訂單：${added.map(o => `#${o.order_id}`).join("、")}`);
    if (changed.length) msg.push(changed.map(o => `訂單 #${o.order_id} 變為「${statuses[o.order_status]}」`).join("；"));
    notice(msg.join("；"), "success");
  }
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
  // 換篩選條件時清掉舊紀錄，避免把篩選結果誤判成「新訂單」
  $("#status-filter").addEventListener("change", () => { knownAdminStatus = null; run(loadAdminOrders); });
  run(loadAdminOrders);
  startPolling(loadAdminOrders);
}
