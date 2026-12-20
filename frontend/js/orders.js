let knownStatus = null;   // 上一次看到的各訂單狀態，用來偵測管理員改了哪一筆

async function loadOrders() {
  const orders = await api("/orders", { auth: true });
  const { changed } = orderChanges(knownStatus, orders);
  knownStatus = statusMap(orders);
  $("#orders").innerHTML = orders.length ? `<section class="panel"><div class="table-responsive"><table class="table"><thead><tr><th>訂單編號</th><th>日期</th><th>狀態</th><th>品項數</th><th>總金額</th><th></th></tr></thead><tbody>${orders.map(o => `<tr data-row="${o.order_id}"><td>#${o.order_id}</td><td>${dateText(o.created_at)}</td><td>${statusBadge(o.order_status)}</td><td>${o.item_count}</td><td>${money(o.total_amount)}</td><td><a href="order.html?id=${o.order_id}">查看明細 →</a></td></tr>`).join("")}</tbody></table></div></section>` : empty("還沒有訂單，為愛車挑選零件吧");
  if (changed.length) {
    flashRows(changed.map(o => o.order_id));
    notice(changed.map(o => `訂單 #${o.order_id} 已更新為「${statuses[o.order_status]}」`).join("；"), "success");
  }
}
if (requireLogin()) {
  run(loadOrders);
  $("#refresh").addEventListener("click", event => busy(event.currentTarget, loadOrders));
  startPolling(loadOrders);
}
