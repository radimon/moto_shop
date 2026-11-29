async function loadFavorites() {
  const favorites = await api("/favorites", { auth: true });
  $("#favorites").innerHTML = favorites.length ? favorites.map(p => partCard(p, `<button class="btn btn-outline-secondary w-100 mt-2" type="button" data-remove="${p.part_id}">取消收藏</button>`)).join("") : empty("還沒有收藏的零件");
  bindAdd($("#favorites"), favorites);
  $("#favorites").querySelectorAll("[data-remove]").forEach(b => b.addEventListener("click", () => busy(b, async () => {
    await api(`/favorites/${b.dataset.remove}`, { method: "DELETE", auth: true }); await loadFavorites(); notice("已取消收藏", "success");
  })));
}
if (requireLogin()) run(loadFavorites);
