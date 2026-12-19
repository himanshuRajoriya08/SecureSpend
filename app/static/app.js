const state = { page: 1, authed: false, mode: "login", transactions: [] };
let toastTimer;

function getCookie(name) {
  const value = document.cookie.split("; ").find(row => row.startsWith(name + "="));
  return value ? decodeURIComponent(value.split("=").slice(1).join("=")) : null;
}

function csrfHeaders(url) {
  const headers = { "Content-Type": "application/json" };
  const cookieName = url.startsWith("/auth/refresh") ? "csrf_refresh_token" : "csrf_access_token";
  const csrfToken = getCookie(cookieName);
  if (csrfToken) headers["X-CSRF-TOKEN"] = csrfToken;
  return headers;
}

async function api(url, options = {}, retryAfterRefresh = true) {
  const response = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: { ...csrfHeaders(url), ...(options.headers || {}) },
  });
  const body = await response.json().catch(() => ({ success: false, error: "Unexpected response" }));

  if (response.status === 401 && retryAfterRefresh && !url.startsWith("/auth/")) {
    try {
      const refreshed = await fetch("/auth/refresh", {
        method: "POST",
        credentials: "same-origin",
        headers: csrfHeaders("/auth/refresh"),
        body: "{}",
      });
      if (refreshed.ok) return api(url, options, false);
    } catch {
      // The original request error is more useful to the caller.
    }
  }

  if (!response.ok) {
    const error = new Error(body.message || body.error || "Request failed");
    error.status = response.status;
    throw error;
  }
  return body;
}

function money(value) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(Number(value || 0));
}

function setVisible(id, visible) {
  document.getElementById(id).classList.toggle("hidden", !visible);
}

function escapeHtml(value) {
  const el = document.createElement("div");
  el.textContent = value ?? "";
  return el.innerHTML;
}

function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = `toast ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.add("hidden"), 4000);
}

function showApiError(error) {
  if (!document.getElementById("authView").classList.contains("hidden")) {
    document.getElementById("authMessage").textContent = error.message;
  } else {
    showToast(error.message, "error");
  }
}

async function loadTransactions() {
  const search = document.getElementById("searchInput").value.trim();
  const sort = document.getElementById("sortSelect").value;
  const [transactions, summary] = await Promise.all([
    api(`/expenses/?page=${state.page}&per_page=20&search=${encodeURIComponent(search)}&sort=${sort}`),
    api("/expenses/summary"),
  ]);
  state.transactions = transactions.data.items;
  renderTransactions(transactions.data);
  document.getElementById("earningStat").textContent = money(summary.data.total_earnings);
  document.getElementById("spendingStat").textContent = money(summary.data.total_spending);
  document.getElementById("balanceStat").textContent = money(summary.data.net_balance);
}

function renderTransactions(data) {
  const html = data.items.map(item => {
    const income = item.earning != null;
    const amount = income ? item.earning : item.spending;
    const date = item.date ? new Date(item.date).toLocaleDateString() : "No date";
    return `<div class="transaction">
      <div>
        <strong>${escapeHtml(item.title)}</strong>
        <small>${escapeHtml(item.description)} · ${date}</small>
        <div class="transaction-actions">
          <button type="button" data-action="edit" data-id="${Number(item.id)}">Edit</button>
          <button type="button" data-action="delete" data-id="${Number(item.id)}">Delete</button>
        </div>
      </div>
      <div class="amount ${income ? "earning" : "spending"}">${income ? "+" : "-"}${money(amount)}</div>
    </div>`;
  }).join("") || '<p style="padding:20px;color:#6b7280">No transactions found.</p>';
  document.getElementById("transactionList").innerHTML = html;
  document.getElementById("recentList").innerHTML = html;
  document.getElementById("pager").innerHTML = Array.from({ length: data.pages }, (_, i) =>
    `<button data-page="${i + 1}" ${i + 1 === data.page ? "disabled" : ""}>${i + 1}</button>`).join("");
}

function setAuthMode(mode) {
  state.mode = mode;
  const registering = mode === "register";
  document.getElementById("authTitle").textContent = registering ? "Create your account" : "Welcome back";
  document.getElementById("authSubtitle").textContent = registering
    ? "Start tracking your money."
    : "Sign in to manage your finances.";
  document.getElementById("authSubmit").textContent = registering ? "Create account" : "Sign in";
  document.getElementById("authToggle").textContent = registering
    ? "Already have an account?"
    : "Create an account";
  setVisible("nameField", registering);
  setVisible("otpField", registering);
  setVisible("sendOtpBtn", registering);
  setVisible("forgotPasswordBtn", !registering);
  document.querySelector('[name="user_name"]').required = registering;
  document.querySelector('[name="otp"]').required = registering;
}

async function checkSession() {
  try {
    await api("/accounts/me");
    state.authed = true;
  } catch (error) {
    state.authed = false;
    if (error.status !== 401 && error.status !== 403) showToast(error.message, "error");
  }
  setVisible("authView", !state.authed);
  setVisible("dashboardView", state.authed);
  setVisible("transactionsView", false);
  setVisible("addBtn", state.authed);
  document.querySelector(".sidebar").classList.toggle("hidden", !state.authed);
  if (state.authed) loadTransactions().catch(showApiError);
}

document.getElementById("authToggle").addEventListener("click", () => {
  setAuthMode(state.mode === "login" ? "register" : "login");
});

document.getElementById("sendOtpBtn").addEventListener("click", async () => {
  const email = document.querySelector('#authForm [name="email"]').value;
  try {
    const result = await api("/auth/verify_email", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    document.getElementById("authMessage").textContent = result.message;
  } catch (error) {
    showApiError(error);
  }
});

document.getElementById("forgotPasswordBtn").addEventListener("click", async () => {
  const email = document.querySelector('#authForm [name="email"]').value;
  const message = document.getElementById("authMessage");
  if (!email) {
    message.textContent = "Enter your email address first.";
    return;
  }
  try {
    const result = await api("/auth/forgot_password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    message.textContent = result.message;
  } catch (error) {
    showApiError(error);
  }
});

document.getElementById("authForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = Object.fromEntries(new FormData(event.currentTarget));
  const message = document.getElementById("authMessage");
  message.textContent = "";
  try {
    if (state.mode === "login") {
      await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: form.email, password: form.password }),
      });
      await checkSession();
    } else {
      form.otp = Number(form.otp);
      await api("/auth/register", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setAuthMode("login");
      message.textContent = "Account verified. You can now sign in.";
    }
  } catch (error) {
    showApiError(error);
  }
});

document.getElementById("logoutBtn").addEventListener("click", async () => {
  try {
    await api("/auth/logout", { method: "POST", body: "{}" });
    location.reload();
  } catch (error) {
    if (error.status === 401) location.reload();
    else showApiError(error);
  }
});

document.querySelectorAll(".nav-item[data-view]").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll(".nav-item[data-view]").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  const dashboard = button.dataset.view === "dashboard";
  setVisible("dashboardView", dashboard);
  setVisible("transactionsView", !dashboard);
  document.getElementById("pageTitle").textContent = dashboard ? "Overview" : "Transactions";
}));

document.getElementById("addBtn").addEventListener("click", () => {
  const form = document.getElementById("expenseForm");
  form.reset();
  form.elements.id.value = "";
  document.getElementById("expenseDialogTitle").textContent = "Add transaction";
  document.getElementById("expenseDialog").showModal();
});

document.getElementById("closeDialog").addEventListener("click", () => {
  document.getElementById("expenseDialog").close();
});

document.getElementById("expenseForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const id = form.get("id");
  const type = form.get("type");
  const payload = {
    title: form.get("title"),
    description: form.get("description"),
    [type]: form.get("amount"),
  };
  if (form.get("date")) payload.date = new Date(form.get("date")).toISOString();
  try {
    await api(id ? `/expenses/${id}` : "/expenses/", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    document.getElementById("expenseDialog").close();
    state.page = 1;
    await loadTransactions();
    showToast(id ? "Transaction updated." : "Transaction added.");
  } catch (error) {
    showApiError(error);
  }
});

async function handleTransactionAction(event) {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const id = Number(button.dataset.id);
  const item = state.transactions.find(transaction => transaction.id === id);
  if (button.dataset.action === "edit" && item) {
    const form = document.getElementById("expenseForm");
    form.elements.id.value = item.id;
    form.elements.title.value = item.title;
    form.elements.type.value = item.earning != null ? "earning" : "spending";
    form.elements.amount.value = item.earning ?? item.spending;
    form.elements.description.value = item.description;
    form.elements.date.value = "";
    if (item.date) {
      const date = new Date(item.date);
      form.elements.date.value = new Date(date.getTime() - date.getTimezoneOffset() * 60000)
        .toISOString().slice(0, 16);
    }
    document.getElementById("expenseDialogTitle").textContent = "Edit transaction";
    document.getElementById("expenseDialog").showModal();
    return;
  }
  if (button.dataset.action === "delete" && window.confirm("Delete this transaction?")) {
    try {
      await api(`/expenses/${id}`, { method: "DELETE" });
      await loadTransactions();
      showToast("Transaction deleted.");
    } catch (error) {
      showApiError(error);
    }
  }
}

document.getElementById("transactionList").addEventListener("click", handleTransactionAction);
document.getElementById("recentList").addEventListener("click", handleTransactionAction);
document.getElementById("searchInput").addEventListener("input", () => {
  clearTimeout(state.searchTimer);
  state.searchTimer = setTimeout(() => {
    state.page = 1;
    loadTransactions().catch(showApiError);
  }, 250);
});
document.getElementById("sortSelect").addEventListener("change", () => {
  loadTransactions().catch(showApiError);
});
document.getElementById("pager").addEventListener("click", event => {
  if (event.target.dataset.page) {
    state.page = Number(event.target.dataset.page);
    loadTransactions().catch(showApiError);
  }
});

checkSession();
