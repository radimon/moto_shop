$("#email").value = params.get("email") || "";
if (params.get("email_failed")) notice("帳號已建立，但驗證信寄送失敗，請稍後重新寄送。", "warning");
function updateCooldown() {
  const until = Number(sessionStorage.getItem(`resend:${$("#email").value.trim()}`)) || 0;
  const seconds = Math.max(0, Math.ceil((until - Date.now()) / 1000));
  $("#resend").disabled = seconds > 0 || resendPending;
  $("#resend").textContent = seconds ? `${seconds} 秒後可重新寄送` : "重新寄送驗證碼";
}
let resendPending = false;
updateCooldown(); setInterval(updateCooldown, 1000); $("#email").addEventListener("input", updateCooldown);
$("#verify-form").addEventListener("submit", event => {
  event.preventDefault(); busy(event.submitter, async () => {
    const email = $("#email").value.trim();
    await api("/auth/verify-email", { method: "POST", body: { email, code: $("#code").value } });
    location.href = `login.html?verified=1&email=${encodeURIComponent(email)}`;
  });
});
$("#resend").addEventListener("click", async () => {
  if (!$("#email").reportValidity() || $("#resend").disabled) return;
  resendPending = true; updateCooldown(); clearNotice();
  const email = $("#email").value.trim();
  try {
    await api("/auth/resend-code", { method: "POST", body: { email } });
    sessionStorage.setItem(`resend:${email}`, String(Date.now() + 60000)); notice("已提出寄送要求，請檢查驗證碼。", "success");
  } catch (err) {
    if (err.status === 429) sessionStorage.setItem(`resend:${email}`, String(Date.now() + 60000));
    notice(err.status === 429 ? "寄送過於頻繁，請稍後再試。" : err.message);
  } finally { resendPending = false; updateCooldown(); }
});
