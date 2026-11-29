function renderCart() {
  const cart = getCart();
  if (!cart.length) { $("#cart-content").innerHTML = empty("購物車還是空的"); return; }
  $("#cart-content").innerHTML = `<section class="panel"><div class="table-responsive"><table class="table"><thead><tr><th>零件</th><th>參考單價</th><th>數量</th><th>小計</th><th>操作</th></tr></thead><tbody>${cart.map(i => `<tr><td><a href="part.html?id=${i.part_id}">${esc(i.part_name)}</a></td><td>${money(i.price)}</td><td><input class="form-control quantity" type="number" min="1" max="99" step="1" required value="${i.quantity}" data-quantity="${i.part_id}" aria-label="${esc(i.part_name)}的數量"></td><td>${money(i.price * i.quantity)}</td><td><button class="btn btn-sm btn-outline-danger" type="button" data-remove="${i.part_id}">移除</button></td></tr>`).join("")}</tbody></table></div><div class="d-flex justify-content-between align-items-center flex-wrap gap-3 mt-3"><div><span class="muted">參考總計</span><strong class="price ms-3">${money(cart.reduce((n, i) => n + i.price * i.quantity, 0))}</strong><p class="form-text mb-0">實際價格與庫存以下單時系統確認為準。</p></div><button class="btn btn-dark" id="checkout" type="button">${isLoggedIn() ? "確認下單 →" : "登入並結帳 →"}</button></div></section>`;
  $("#cart-content").querySelectorAll("[data-quantity]").forEach(input => input.addEventListener("change", () => {
    try { updateQuantity(Number(input.dataset.quantity), Number(input.value)); clearNotice(); } catch (err) { notice(err.message); } renderCart();
  }));
  $("#cart-content").querySelectorAll("[data-remove]").forEach(button => button.addEventListener("click", () => { removeFromCart(Number(button.dataset.remove)); renderCart(); }));
  $("#checkout").addEventListener("click", event => {
    if (!requireLogin()) return;
    busy(event.currentTarget, async () => {
      const order = await api("/orders", { method: "POST", auth: true, body: { items: getCart().map(i => ({ part_id: i.part_id, quantity: i.quantity })) } });
      clearCart(); location.href = `order.html?id=${order.order_id}`;
    });
  });
}
renderCart();
window.addEventListener("storage", event => { if (event.key === "cart") renderCart(); });
