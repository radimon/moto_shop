let profile;
if (requireLogin()) run(async () => {
  profile = await api("/users/me", { auth: true });
  $("#email").value = profile.email; $("#user-name").value = profile.user_name; $("#phone").value = profile.phone;
  $("#save-profile").disabled = false;
  $("#profile-form").addEventListener("submit", event => {
    event.preventDefault(); busy(event.submitter, async () => {
      const body = {};
      if ($("#user-name").value.trim() !== profile.user_name) body.user_name = $("#user-name").value.trim();
      if ($("#phone").value !== profile.phone) body.phone = $("#phone").value;
      if (!Object.keys(body).length) { notice("資料沒有變更。", "info"); return; }
      profile = await api("/users/me", { method: "PUT", auth: true, body });
      localStorage.setItem("user", JSON.stringify({ user_id: profile.user_id, user_name: profile.user_name, role: profile.role }));
      notice("會員資料已更新", "success");
    });
  });
});
