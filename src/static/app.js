const state = {
  user: null,
  categories: [],
};

const el = (id) => document.getElementById(id);

function showFeedback(elementId, message, type) {
  const box = el(elementId);
  box.textContent = message;
  box.className = `feedback ${type}`;
  box.classList.remove("hidden");
}

function hideFeedback(elementId) {
  el(elementId).classList.add("hidden");
}

async function apiFetch(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json();
  if (!response.ok || data.ok === false) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = String(text ?? "");
  return div.innerHTML;
}

function updateAuthUI() {
  const userControls = el("userControls");
  const guestControls = el("guestControls");
  const badge = el("currentUserBadge");
  const gate = el("authGateBadge");
  const reporterInput = el("itemReporter");

  if (state.user) {
    userControls.classList.remove("hidden");
    guestControls.classList.add("hidden");
    badge.textContent = `${state.user.full_name} (@${state.user.username})`;
    gate.textContent = `Signed in as @${state.user.username}`;
    gate.classList.add("ok");
    if (!reporterInput.value.trim()) {
      reporterInput.value = state.user.username;
    }
  } else {
    userControls.classList.add("hidden");
    guestControls.classList.remove("hidden");
    gate.textContent = "Guest mode — Sign in to submit";
    gate.classList.remove("ok");
  }
}

function updateStats(stats) {
  if (!stats) return;
  el("statTotal").textContent = stats.total ?? 0;
  el("statLost").textContent = stats.lost ?? 0;
  el("statFound").textContent = stats.found ?? 0;
  el("statResolved").textContent = stats.resolved ?? 0;
}

function renderItems(items, message) {
  const container = el("itemsContainer");
  const countLabel = el("searchCountLabel");
  countLabel.textContent = message;

  if (!items.length) {
    container.innerHTML = `
      <div class="empty-state">
        <strong>No matching items found</strong>
        <p>Try clearing filters or searching with a broader keyword.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = items
    .map((item) => {
      const canResolve =
        state.user &&
        (state.user.role === "admin" ||
          state.user.username.toLowerCase() === item.reporter.toLowerCase());
      const resolveBtn =
        canResolve && item.status === "open"
          ? `<button type="button" class="btn btn-outline btn-sm" onclick="updateItemStatus(${item.id}, 'claimed')">Mark Claimed</button>
             <button type="button" class="btn btn-ghost btn-sm" onclick="updateItemStatus(${item.id}, 'resolved')">Mark Resolved</button>`
          : "";

      return `
        <article class="item-card">
          <div class="item-top">
            <h3 class="item-title">${escapeHtml(item.item_name)}</h3>
            <div class="badges">
              <span class="badge badge-${escapeHtml(item.item_type)}">${escapeHtml(item.item_type)}</span>
              <span class="badge badge-${escapeHtml(item.status)}">${escapeHtml(item.status)}</span>
            </div>
          </div>
          <p class="item-desc">${escapeHtml(item.description)}</p>
          <div class="item-meta">
            <span><strong>Category:</strong> ${escapeHtml(item.category)}</span>
            <span><strong>Location:</strong> ${escapeHtml(item.location)}</span>
            <span><strong>Date:</strong> ${escapeHtml(item.item_date)}</span>
            <span><strong>Reporter:</strong> @${escapeHtml(item.reporter)}</span>
          </div>
          <div class="item-actions">
            <button type="button" class="btn btn-ghost btn-sm" onclick="checkMatches(${item.id})">Find Matches</button>
            ${resolveBtn}
          </div>
          <div id="itemMatch-${item.id}" class="match-box hidden"></div>
        </article>
      `;
    })
    .join("");
}

async function loadItems() {
  const params = new URLSearchParams();
  const q = el("searchKeyword").value.trim();
  const category = el("searchCategory").value;
  const type = el("searchType").value;
  const status = el("searchStatus").value;
  if (q) params.set("q", q);
  if (category) params.set("category", category);
  if (type) params.set("type", type);
  if (status) params.set("status", status);

  const data = await apiFetch(`/api/items?${params.toString()}`);
  updateStats(data.stats);
  renderItems(data.items, data.message);
}

window.checkMatches = async function checkMatches(itemId) {
  const target = el(`itemMatch-${itemId}`);
  try {
    const data = await apiFetch(`/api/items/${itemId}/matches`);
    if (!data.matches.length) {
      target.innerHTML = "<strong>No opposite-type matches found yet in this category.</strong>";
    } else {
      target.innerHTML = `
        <strong>Suggested opposite-type matches:</strong>
        <ul>
          ${data.matches
            .map(
              (m) =>
                `<li><strong>[${escapeHtml(m.item_type.toUpperCase())}]</strong> ${escapeHtml(m.item_name)} — ${escapeHtml(m.location)} (${escapeHtml(m.item_date)}, @${escapeHtml(m.reporter)})</li>`
            )
            .join("")}
        </ul>
      `;
    }
    target.classList.remove("hidden");
  } catch (err) {
    target.innerHTML = escapeHtml(err.message);
    target.classList.remove("hidden");
  }
};

window.updateItemStatus = async function updateItemStatus(itemId, newStatus) {
  try {
    await apiFetch(`/api/items/${itemId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus }),
    });
    await loadItems();
  } catch (err) {
    alert(err.message);
  }
};

async function init() {
  const isGuestMode = new URLSearchParams(window.location.search).get("guest") === "1";

  try {
    const me = await apiFetch("/api/me");
    state.user = me.user;
  } catch {
    state.user = null;
    if (!isGuestMode) {
      window.location.href = "/login";
      return;
    }
  }

  el("itemDate").value = new Date().toISOString().slice(0, 10);

  const meta = await apiFetch("/api/meta");
  state.categories = meta.categories;
  const itemCat = el("itemCategory");
  const searchCat = el("searchCategory");
  meta.categories.forEach((cat) => {
    itemCat.add(new Option(cat, cat));
    searchCat.add(new Option(cat, cat));
  });

  updateAuthUI();
  await loadItems();
}

el("logoutBtn").addEventListener("click", async () => {
  await apiFetch("/api/logout", { method: "POST", body: "{}" });
  window.location.href = "/login";
});

el("reportForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideFeedback("reportFeedback");
  el("matchAlertBox").classList.add("hidden");

  if (!state.user) {
    showFeedback("reportFeedback", "Please sign in on the login page before submitting an item.", "error");
    return;
  }

  try {
    const data = await apiFetch("/api/items", {
      method: "POST",
      body: JSON.stringify({
        type: el("itemType").value,
        category: el("itemCategory").value,
        item_name: el("itemName").value,
        location: el("itemLocation").value,
        date: el("itemDate").value,
        reporter: el("itemReporter").value,
        description: el("itemDescription").value,
      }),
    });
    showFeedback(
      "reportFeedback",
      `Reported '${data.item.item_name}' (#${data.item.id}) successfully.`,
      "success"
    );
    el("itemName").value = "";
    el("itemLocation").value = "";
    el("itemDescription").value = "";

    if (data.potential_matches && data.potential_matches.length) {
      el("matchAlertList").innerHTML = data.potential_matches
        .map(
          (m) =>
            `<li><strong>[${escapeHtml(m.item_type.toUpperCase())}]</strong> ${escapeHtml(m.item_name)} — ${escapeHtml(m.location)} (${escapeHtml(m.item_date)})</li>`
        )
        .join("");
      el("matchAlertBox").classList.remove("hidden");
    }
    await loadItems();
  } catch (err) {
    showFeedback("reportFeedback", err.message, "error");
  }
});

el("searchForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  await loadItems();
});

el("resetSearchBtn").addEventListener("click", async () => {
  el("searchKeyword").value = "";
  el("searchCategory").value = "";
  el("searchType").value = "";
  el("searchStatus").value = "";
  await loadItems();
});

init().catch((err) => {
  console.error("Failed to initialize app:", err);
});
