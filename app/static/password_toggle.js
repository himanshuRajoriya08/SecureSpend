document.querySelectorAll("[data-password-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    const input = button.parentElement.querySelector("input");
    const [showIcon, hideIcon] = button.querySelectorAll("svg");
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    showIcon.classList.toggle("hidden", visible);
    hideIcon.classList.toggle("hidden", !visible);
    button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
    button.setAttribute("aria-pressed", String(visible));
  });
});
