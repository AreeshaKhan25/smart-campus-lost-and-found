const el = (id) => document.getElementById(id);

function showFeedback(id, msg, type = "error") {
  const box = el(id);
  box.textContent = msg;
  box.className = `feedback ${type}`;
  box.classList.remove("hidden");
}

function hideFeedback(id) {
  el(id).classList.add("hidden");
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

function wirePasswordToggle(btnId, inputId) {
  el(btnId).addEventListener("click", () => {
    const input = el(inputId);
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    el(btnId).textContent = isHidden ? "Hide" : "Show";
  });
}

el("tabLoginBtn").addEventListener("click", () => {
  el("tabLoginBtn").classList.add("active");
  el("tabRegisterBtn").classList.remove("active");
  el("loginForm").classList.remove("hidden");
  el("registerForm").classList.add("hidden");
  el("panelHeading").textContent = "Welcome back";
  el("panelSubheading").textContent = "Sign in with your campus portal account.";
  hideFeedback("registerFeedback");
});

el("tabRegisterBtn").addEventListener("click", () => {
  el("tabRegisterBtn").classList.add("active");
  el("tabLoginBtn").classList.remove("active");
  el("registerForm").classList.remove("hidden");
  el("loginForm").classList.add("hidden");
  el("panelHeading").textContent = "Create account";
  el("panelSubheading").textContent = "Register to report and resolve campus items.";
  hideFeedback("loginFeedback");
});

document.querySelectorAll(".demo-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    el("loginUsername").value = chip.dataset.user || "";
    el("loginPassword").value = chip.dataset.pass || "";
    hideFeedback("loginFeedback");
  });
});

el("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideFeedback("loginFeedback");
  try {
    await apiFetch("/api/login", {
      method: "POST",
      body: JSON.stringify({
        username: el("loginUsername").value,
        password: el("loginPassword").value,
      }),
    });
    window.location.href = "/";
  } catch (err) {
    showFeedback("loginFeedback", err.message, "error");
  }
});

el("registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideFeedback("registerFeedback");
  try {
    await apiFetch("/api/register", {
      method: "POST",
      body: JSON.stringify({
        username: el("regUsername").value,
        full_name: el("regFullName").value,
        password: el("regPassword").value,
      }),
    });
    window.location.href = "/";
  } catch (err) {
    showFeedback("registerFeedback", err.message, "error");
  }
});

async function init() {
  wirePasswordToggle("toggleLoginPw", "loginPassword");
  wirePasswordToggle("toggleRegPw", "regPassword");

  try {
    const me = await apiFetch("/api/me");
    if (me.user) {
      window.location.href = "/";
      return;
    }
  } catch {
    // Stay on login page
  }

  try {
    const data = await apiFetch("/api/items");
    if (data.stats) {
      el("heroTotal").textContent = data.stats.total ?? 0;
      el("heroOpen").textContent = data.stats.open ?? 0;
      el("heroResolved").textContent = data.stats.resolved ?? 0;
    }
  } catch {
    // Ignore stats error on login view
  }
}

init();
