function currentUser() { try { return JSON.parse(localStorage.getItem("user")); } catch { return null; } }
function isLoggedIn() { return !!localStorage.getItem("token"); }
function isAdmin() { return isLoggedIn() && currentUser()?.role === "admin"; }
function saveLogin(response) {
  localStorage.setItem("token", response.access_token);
  localStorage.setItem("user", JSON.stringify(response.user));
}
function redirectLogin() {
  const next = location.pathname.split("/").pop() + location.search;
  location.href = `login.html?next=${encodeURIComponent(next)}`;
}
function loginDestination() {
  const next = new URLSearchParams(location.search).get("next") || "index.html";
  return /^(index|part|cart|garage|maintenance|orders|order|me|favorites|admin-orders|admin-parts)\.html(?:\?[^#\\]*)?$/.test(next) ? next : "index.html";
}
function logout() {
  localStorage.removeItem("token"); localStorage.removeItem("user");
  clearCart();
  location.href = "index.html";
}
function requireLogin() { if (!isLoggedIn()) { redirectLogin(); return false; } return true; }
function requireAdmin() { if (!requireLogin()) return false; if (!isAdmin()) { location.href = "index.html"; return false; } return true; }
function renderNav() {
  const links = [["index.html", "零件商城"]];
  if (isLoggedIn()) links.push(["garage.html", "我的車庫"], ["orders.html", "我的訂單"], ["favorites.html", "收藏"], ["me.html", "會員中心"]);
  if (isAdmin()) links.push(["admin-orders.html", "後台：訂單"], ["admin-parts.html", "後台：零件"]);
  const page = location.pathname.split("/").pop() || "index.html";
  document.querySelector("#navbar").innerHTML = `<div class="container"><a class="navbar-brand" href="index.html"><span class="brand-mark">M</span> MOTO<span class="brand-light">SHOP</span></a><button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navigation" aria-controls="navigation" aria-expanded="false" aria-label="展開導覽"><span class="navbar-toggler-icon"></span></button><div class="collapse navbar-collapse" id="navigation"><div class="navbar-nav me-auto">${links.map(([href, title]) => `<a class="nav-link ${page === href ? "active" : ""}" ${page === href ? 'aria-current="page"' : ''} href="${href}">${title}</a>`).join("")}</div><div class="navbar-nav align-items-lg-center"><a class="nav-link" href="cart.html">購物車 <span id="cart-count" class="badge rounded-pill text-bg-dark">0</span></a>${isLoggedIn() ? '<button class="nav-link text-start" id="logout" type="button">登出</button>' : '<a class="nav-link" href="login.html">登入</a><a class="btn btn-dark btn-sm ms-lg-2" href="register.html">建立帳號</a>'}</div></div></div>`;
  document.querySelector("#logout")?.addEventListener("click", logout);
}
renderNav();
