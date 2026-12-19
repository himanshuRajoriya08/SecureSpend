const resetForm = document.getElementById("resetForm");
const resetMessage = document.getElementById("resetMessage");
const resetSubmit = document.getElementById("resetSubmit");
const token = new URLSearchParams(location.hash.slice(1)).get("token");

if (!token) {
  resetMessage.textContent = "This password reset link is invalid or has expired.";
  resetSubmit.disabled = true;
}

resetForm.addEventListener("submit", async event => {
  event.preventDefault();
  const form = new FormData(resetForm);
  const password = form.get("password");
  if (password !== form.get("confirm_password")) {
    resetMessage.textContent = "The passwords do not match.";
    return;
  }

  resetSubmit.disabled = true;
  resetMessage.textContent = "";
  try {
    const response = await fetch("/auth/reset_password", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, password }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.message || body.error || "Unable to reset password.");
    resetMessage.textContent = body.message || "Password reset successfully. You can now sign in.";
    resetSubmit.textContent = "Password reset";
  } catch (error) {
    resetMessage.textContent = error.message;
    resetSubmit.disabled = false;
  }
});
