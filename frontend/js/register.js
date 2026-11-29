const rules = [["大寫字母", /[A-Z]/], ["小寫字母", /[a-z]/], ["數字", /[0-9]/], ["特殊符號", /[^A-Za-z0-9]/]];
function validatePassword() {
  const password = $("#password").value;
  $("#password-rules").innerHTML = rules.map(([label, regex]) => `<span class="rule ${regex.test(password) ? "met" : ""}">${regex.test(password) ? "✓ " : "○ "}${label}</span>`).join("");
  $("#password").setCustomValidity(password.length >= 8 && rules.filter(([, re]) => re.test(password)).length >= 3 ? "" : "密碼至少 8 字，且包含四種條件中的至少三種。");
  $("#confirm-password").setCustomValidity($("#confirm-password").value === password ? "" : "兩次輸入的密碼不一致");
}
$("#password").addEventListener("input", validatePassword); $("#confirm-password").addEventListener("input", validatePassword); validatePassword();
$("#register-form").addEventListener("submit", event => {
  event.preventDefault(); busy(event.submitter, async () => {
    const email = $("#email").value.trim();
    const response = await api("/auth/register", { method: "POST", body: { user_name: $("#user-name").value.trim(), email, password: $("#password").value, phone: $("#phone").value } });
    sessionStorage.setItem(`resend:${email}`, String(Date.now() + 60000));
    location.href = `verify.html?email=${encodeURIComponent(email)}${response.email_sent === false ? "&email_failed=1" : ""}`;
  });
});
