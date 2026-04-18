const form = document.getElementById("request-form");
const submitButton = document.getElementById("submit-btn");
const statusBox = document.getElementById("form-status");

const totalCount = document.getElementById("total-count");
const pendingCount = document.getElementById("pending-count");
const resolvedCount = document.getElementById("resolved-count");
const latestList = document.getElementById("latest-list");
const tableBody = document.getElementById("requests-body");

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(isoDate) {
  const date = new Date(isoDate);
  return Number.isNaN(date.getTime())
    ? "N/A"
    : date.toLocaleString("bg-BG", { dateStyle: "short", timeStyle: "short" });
}

function setStatus(text, type) {
  statusBox.textContent = text;
  statusBox.className = `status ${type}`;
}

function renderTable(submissions) {
  if (!submissions.length) {
    tableBody.innerHTML = '<tr><td colspan="7" class="empty">No requests yet.</td></tr>';
    return;
  }

  tableBody.innerHTML = submissions
    .map((item) => {
      const topic = escapeHtml(item.topic || "other");
      const priority = escapeHtml(item.priority || "medium");
      const status = escapeHtml(item.status || "pending");
      return `
        <tr>
          <td>${escapeHtml(item.id || "-")}</td>
          <td>${escapeHtml(item.name || "-")}</td>
          <td><span class="topic-badge">${topic}</span></td>
          <td><span class="priority-badge priority-${priority}">${priority}</span></td>
          <td>${status}</td>
          <td>${escapeHtml(formatDate(item.created_at))}</td>
          <td><button type="button" class="table-action-btn" data-id="${escapeHtml(
            item.id || ""
          )}">Delete</button></td>
        </tr>
      `;
    })
    .join("");
}

function renderLatest(submissions) {
  if (!submissions.length) {
    latestList.innerHTML = "<li>No requests submitted yet.</li>";
    return;
  }

  latestList.innerHTML = submissions
    .slice(0, 5)
    .map(
      (item) =>
        `<li><strong>${escapeHtml(item.name)}</strong> - ${escapeHtml(
          item.topic
        )} (${escapeHtml(item.priority)})<br>${escapeHtml(
          formatDate(item.created_at)
        )}</li>`
    )
    .join("");
}

function renderDashboard(payload) {
  const stats = payload.stats || {};
  const submissions = Array.isArray(payload.submissions) ? payload.submissions : [];

  totalCount.textContent = String(stats.total ?? submissions.length);
  pendingCount.textContent = String(stats.pending ?? 0);
  resolvedCount.textContent = String(stats.resolved ?? 0);

  renderLatest(submissions);
  renderTable(submissions);
}

async function loadSubmissions() {
  try {
    const response = await fetch("/api/submissions");
    if (!response.ok) {
      throw new Error(`Server returned ${response.status}`);
    }
    const payload = await response.json();
    renderDashboard(payload);
  } catch (error) {
    setStatus(`Cannot load data: ${error.message}`, "error");
  }
}

function getFormPayload() {
  const data = new FormData(form);
  return {
    name: String(data.get("name") || "").trim(),
    email: String(data.get("email") || "").trim(),
    topic: String(data.get("topic") || "general").trim(),
    priority: String(data.get("priority") || "medium").trim(),
    message: String(data.get("message") || "").trim(),
  };
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("Submitting request...", "");
  submitButton.disabled = true;

  try {
    const response = await fetch("/api/submissions", {
      method: "POST",
      headers: { "Content-Type": "application/json; charset=utf-8" },
      body: JSON.stringify(getFormPayload()),
    });
    const payload = await response.json();

    if (!response.ok) {
      const details = payload.errors ? payload.errors.join(" ") : payload.message;
      throw new Error(details || "Invalid request.");
    }

    setStatus("Request submitted successfully.", "success");
    form.reset();
    await loadSubmissions();
  } catch (error) {
    setStatus(`Submission failed: ${error.message}`, "error");
  } finally {
    submitButton.disabled = false;
  }
});

tableBody.addEventListener("click", async (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement) || !target.classList.contains("table-action-btn")) {
    return;
  }

  const submissionId = target.dataset.id || "";
  if (!submissionId) {
    setStatus("Cannot delete: missing request id.", "error");
    return;
  }

  const shouldDelete = window.confirm(`Delete request ${submissionId}?`);
  if (!shouldDelete) {
    return;
  }

  target.setAttribute("disabled", "true");
  setStatus("Deleting request...", "");

  try {
    const response = await fetch(`/api/submissions/${encodeURIComponent(submissionId)}`, {
      method: "DELETE",
    });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.message || "Delete failed.");
    }
    setStatus("Request deleted.", "success");
    await loadSubmissions();
  } catch (error) {
    setStatus(`Delete failed: ${error.message}`, "error");
  } finally {
    target.removeAttribute("disabled");
  }
});

loadSubmissions();
