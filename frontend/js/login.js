$("#email").value = params.get("email") || "";
if (params.get("verified")) notice("Email 驗證完成，請登入。", "success");
$("#login-form").addEventListener("submit", event => {
  event.preventDefault();
  busy(event.submitter, async () => {
    $("#verify-link").hidden = true;
    try {
      const response = await api("/auth/login", { method: "POST", body: { email: $("#email").value.trim(), password: $("#password").value } });
      saveLogin(response); location.href = loginDestination();
    } catch (err) {
      if (err.status === 403) {
        $("#verify-link").href = `verify.html?email=${encodeURIComponent($("#email").value.trim())}`;
        $("#verify-link").hidden = false; throw new Error("Email 尚未驗證，請先完成驗證。");
      }
      if (err.status === 401) throw new Error("帳號或密碼錯誤");
      throw err;
    }
  });
});
