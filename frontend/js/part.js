const partId = Number(params.get("id"));
let selectedPart, favorited = false;
async function loadReviews() {
  const reviews = await api(`/parts/${partId}/reviews`);
  $("#reviews").innerHTML = reviews.length ? reviews.map(r => `<article class="record-item"><div class="d-flex justify-content-between gap-3"><strong>${esc(r.user_name)} · ${Number(r.rating)} / 5</strong><small class="muted">${dateText(r.created_at)}</small></div><p class="mt-2 mb-1 text-break" style="white-space:pre-line">${esc(r.review_text)}</p></article>`).join("") : '<p class="muted">還沒有評論，歡迎分享你的使用心得。</p>';
}
run(async () => {
  if (!Number.isInteger(partId) || partId < 1) throw new Error("找不到這個零件");
  try { selectedPart = await api(`/parts/${partId}`); }
  catch (err) { if (err.status === 404) throw new Error("找不到這個零件"); throw err; }
  const p = selectedPart;
  document.title = `${p.part_name}｜Moto Shop`;
  $("#part").innerHTML = `<section class="panel detail-layout"><div>${image(p, "detail-image")}</div><div><div class="eyebrow">${esc(p.manufacturer_name)} ／ ${esc(p.category_name)}</div><h1 class="mt-3">${esc(p.part_name)}</h1><p class="muted">製造商：${esc(p.manufacturer_name)}（${esc(p.manufacturer_country)}）</p><p id="rating-summary">${p.avg_rating === null ? "尚無評分" : `${Number(p.avg_rating)} / 5`} · ${p.review_count} 則評論</p><strong class="price d-block my-4">${money(p.price)}</strong><p class="muted">${p.stock_quantity ? `目前庫存 ${p.stock_quantity} 件` : "目前缺貨"}</p><form id="add-form" class="d-flex flex-wrap gap-2"><label for="quantity" class="visually-hidden">購買數量</label><input id="quantity" class="form-control quantity" type="number" required min="1" max="${Math.min(99, p.stock_quantity)}" step="1" value="1" ${p.stock_quantity ? "" : "disabled"}><button class="btn btn-dark" type="submit" ${p.stock_quantity ? "" : "disabled"}>加入購物車 ＋</button></form>${isLoggedIn() ? '<button id="favorite" class="btn btn-outline-dark mt-3" type="button" disabled>載入收藏狀態…</button>' : '<a class="d-inline-block mt-3" href="login.html">登入後收藏與評論</a>'}</div></section><section class="panel"><h2>適用車型</h2><div class="fitments">${p.fits_models.length ? p.fits_models.map(m => `<span>${esc(m.brand_name)} ${esc(m.model_name)} · ${esc(m.released_yr)}</span>`).join("") : '<p class="muted">尚未設定適用車型，購買前請先確認。</p>'}</div></section><section class="panel"><h2>車友使用心得</h2><div id="reviews"><p class="muted">載入評論中…</p></div>${isLoggedIn() ? '<form id="review-form" class="mt-4"><h3 class="fs-6">分享使用心得</h3><div class="mb-3"><label for="rating" class="form-label">評分（1～5 分，每 0.5 分一級）</label><input id="rating" class="form-control quantity" type="number" min="1" max="5" step="0.5" required value="5"></div><div class="mb-3"><label for="review-text" class="form-label">評論內容</label><textarea id="review-text" class="form-control" required maxlength="300" rows="3"></textarea></div><button class="btn btn-dark" type="submit">送出評論</button></form>' : ""}</section>`;
  $("#add-form").addEventListener("submit", event => { event.preventDefault(); busy(event.submitter, () => { addToCart(p, Number($("#quantity").value)); notice("已加入購物車", "success"); }); });
  run(loadReviews);
  if (isLoggedIn()) {
    run(async () => {
      const favorites = await api("/favorites", { auth: true }); favorited = favorites.some(f => f.part_id === partId);
      const button = $("#favorite"); button.disabled = false; button.textContent = favorited ? "♥ 已收藏・取消收藏" : "♡ 收藏零件";
      button.addEventListener("click", () => busy(button, async () => {
        await api(favorited ? `/favorites/${partId}` : "/favorites", { method: favorited ? "DELETE" : "POST", auth: true, ...(favorited ? {} : { body: { part_id: partId } }) });
        favorited = !favorited; button.textContent = favorited ? "♥ 已收藏・取消收藏" : "♡ 收藏零件";
      }));
    });
    $("#review-form").addEventListener("submit", event => {
      event.preventDefault(); busy(event.submitter, async () => {
        try { await api(`/parts/${partId}/reviews`, { method: "POST", auth: true, body: { rating: Number($("#rating").value), review_text: $("#review-text").value.trim() } }); }
        catch (err) { if (err.status === 409) throw new Error("你已經評論過了"); throw err; }
        $("#review-form").hidden = true; await loadReviews();
        const refreshed = await api(`/parts/${partId}`); $("#rating-summary").textContent = `${refreshed.avg_rating} / 5 · ${refreshed.review_count} 則評論`;
        notice("謝謝你的分享，評論已送出", "success");
      });
    });
  }
});
