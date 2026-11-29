function getCart() {
  try {
    const cart = JSON.parse(localStorage.getItem("cart"));
    return Array.isArray(cart) ? cart.filter(i => Number.isInteger(i.part_id) && i.part_id > 0 && Number.isInteger(i.quantity) && i.quantity > 0 && i.quantity <= 99 && Number.isFinite(i.price) && i.price >= 0) : [];
  } catch { return []; }
}
function refreshCartCount() { const badge = document.querySelector("#cart-count"); if (badge) badge.textContent = cartCount(); }
function saveCart(cart) { localStorage.setItem("cart", JSON.stringify(cart)); refreshCartCount(); }
function addToCart(part, quantity = 1) {
  const cart = getCart(), item = cart.find(i => i.part_id === part.part_id);
  const total = (item?.quantity || 0) + quantity;
  if (!Number.isInteger(quantity) || quantity < 1 || total > Math.min(99, part.stock_quantity)) throw new Error("數量超過庫存或單項上限（99 件），請調整購物車數量。");
  if (item) item.quantity = total;
  else cart.push({ part_id: part.part_id, part_name: part.part_name, price: part.price, image_url: part.image_url, quantity });
  saveCart(cart);
}
function updateQuantity(partId, quantity) {
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > 99) throw new Error("數量須為 1 到 99 的整數");
  saveCart(getCart().map(i => i.part_id === partId ? { ...i, quantity } : i));
}
function removeFromCart(partId) { saveCart(getCart().filter(i => i.part_id !== partId)); }
function clearCart() { localStorage.removeItem("cart"); refreshCartCount(); }
function cartCount() { return getCart().reduce((n, i) => n + i.quantity, 0); }
window.addEventListener("storage", refreshCartCount);
refreshCartCount();
