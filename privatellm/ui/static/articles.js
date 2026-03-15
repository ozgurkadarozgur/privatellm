function $(id) {
  return document.getElementById(id);
}

function setStatus(kind, text) {
  const pill = $("statusPill");
  pill.classList.remove("pill--ok", "pill--err");
  if (kind === "ok") pill.classList.add("pill--ok");
  if (kind === "err") pill.classList.add("pill--err");
  pill.textContent = text;
}

function prettyJson(value) {
  try {
    return JSON.stringify(value, null, 2);
  } catch (_) {
    return String(value);
  }
}

function setOutput(obj) {
  $("output").textContent = typeof obj === "string" ? obj : prettyJson(obj);
}

function escapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderArticleHtml(html) {
  const sanitizer = window.sanitizeHtml;
  if (typeof sanitizer !== "function") {
    return `<pre class="output">${escapeHtml(String(html || ""))}</pre>`;
  }
  return sanitizer(String(html || ""));
}

async function getJson(path) {
  setStatus("", "loading");
  const startedAt = performance.now();

  const resp = await fetch(path, { method: "GET" });
  const elapsedMs = Math.round(performance.now() - startedAt);
  const contentType = resp.headers.get("content-type") || "";

  let payload;
  if (contentType.includes("application/json")) payload = await resp.json();
  else payload = await resp.text();

  setStatus(resp.ok ? "ok" : "err", `${resp.status} (${elapsedMs}ms)`);
  setOutput({ request: { path }, response: payload });
  if (!resp.ok) throw new Error(typeof payload === "string" ? payload : prettyJson(payload));
  return payload;
}

async function requestJson(method, path, body) {
  setStatus("", "loading");
  const startedAt = performance.now();

  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }

  const resp = await fetch(path, opts);
  const elapsedMs = Math.round(performance.now() - startedAt);
  const contentType = resp.headers.get("content-type") || "";

  let payload;
  if (contentType.includes("application/json")) payload = await resp.json();
  else payload = await resp.text();

  setStatus(resp.ok ? "ok" : "err", `${resp.status} (${elapsedMs}ms)`);
  setOutput({ request: { method, path, body }, response: payload });
  if (!resp.ok) throw new Error(typeof payload === "string" ? payload : prettyJson(payload));
  return payload;
}

function statusBadgeHtml(status) {
  const s = String(status || "active");
  if (s === "suspended") return `<span class="badge badge--suspended">SUSPENDED</span>`;
  return `<span class="badge badge--active">ACTIVE</span>`;
}

function editFormHtml(meta) {
  const createdAtIso = meta.created_at ? new Date(meta.created_at).toISOString() : "";
  return `
    <div class="card card--inner mt" data-role="editForm" style="display:none;">
      <div class="muted small">Edit fields then Save. created_at expects ISO-8601 (e.g. ${escapeHtml(new Date().toISOString())}).</div>

      <label class="label">Topic</label>
      <input class="input" data-field="topic" type="text" value="${escapeHtml(meta.topic || "")}" />

      <label class="label">Created at (ISO)</label>
      <input class="input" data-field="created_at" type="text" value="${escapeHtml(createdAtIso)}" />

      <label class="label">Content (HTML)</label>
      <textarea class="textarea" data-field="article">(load article first)</textarea>

      <div class="row row--gap mt">
        <button type="button" class="btn btn--small" data-action="save">Save</button>
        <button type="button" class="btn btn--small" data-action="cancel">Cancel</button>
      </div>
    </div>
  `;
}

function articleRowHtml(meta) {
  const createdAt = meta.created_at ? new Date(meta.created_at).toISOString().replace("T", " ").replace("Z", " UTC") : "";
  const secondary = (meta.secondary_keywords || []).join(", ");
  const badge = statusBadgeHtml(meta.status);
  const suspendLabel = meta.status === "suspended" ? "Unsuspend" : "Suspend";
  const suspendAction = meta.status === "suspended" ? "unsuspend" : "suspend";

  return `
    <details class="article-item" data-article-id="${meta.id}">
      <summary class="article-summary">
        <div class="article-summary__main">
          <div class="article-summary__topic">${escapeHtml(meta.topic || "(no topic)")} ${badge}</div>
          <div class="muted small">
            #${meta.id}
            ${createdAt ? ` • ${escapeHtml(createdAt)}` : ""}
            ${meta.primary_keyword ? ` • primary: ${escapeHtml(meta.primary_keyword)}` : ""}
            ${secondary ? ` • secondary: ${escapeHtml(secondary)}` : ""}
          </div>
        </div>
        <div class="article-summary__actions">
          <button type="button" class="btn btn--small" data-action="copy-link">Copy link</button>
        </div>
      </summary>
      <div class="article-body" data-role="body">
        <div class="muted small">(not loaded)</div>
      </div>

      <div class="article-body" style="border-top:none; padding-top:0;">
        <div class="article-actions">
          <button type="button" class="btn btn--small" data-action="edit">Edit</button>
          <button type="button" class="btn btn--small" data-action="${suspendAction}">${suspendLabel}</button>
          <button type="button" class="btn btn--small btn--danger" data-action="delete">Delete</button>
        </div>
        ${editFormHtml(meta)}
      </div>
    </details>
  `;
}

function collapseAll() {
  document.querySelectorAll("details.article-item[open]").forEach((d) => {
    d.open = false;
  });
}

async function ensureLoaded(detailsEl) {
  const body = detailsEl.querySelector('[data-role="body"]');
  if (!body) return;
  if (body.dataset.loaded === "1") return;

  const articleId = detailsEl.dataset.articleId;
  body.innerHTML = `<div class="muted small">Loading…</div>`;

  try {
    const data = await getJson(`/v1/articles/${encodeURIComponent(articleId)}`);
    body.dataset.loaded = "1";
    body.innerHTML = `
      <div class="article-content">
        ${renderArticleHtml(data.article || "")}
      </div>
    `;

    // If edit form exists, populate its textarea with the loaded HTML.
    const editForm = detailsEl.querySelector('[data-role="editForm"]');
    if (editForm) {
      const ta = editForm.querySelector('textarea[data-field="article"]');
      if (ta) ta.value = String(data.article || "");
    }
  } catch (e) {
    body.innerHTML = `<div class="muted small">Error: ${escapeHtml(String(e))}</div>`;
  }
}

function wireInteractions(root) {
  // Expand: load content on-demand.
  root.querySelectorAll("details.article-item").forEach((detailsEl) => {
    detailsEl.addEventListener("toggle", () => {
      if (detailsEl.open) ensureLoaded(detailsEl);
    });
  });

  // Button actions inside <summary>
  root.addEventListener("click", async (ev) => {
    const btn = ev.target && ev.target.closest ? ev.target.closest("button[data-action]") : null;
    if (!btn) return;
    ev.preventDefault();
    ev.stopPropagation();

    const action = btn.dataset.action;
    const detailsEl = btn.closest("details.article-item");
    const articleId = detailsEl ? detailsEl.dataset.articleId : null;
    if (!articleId) return;

    if (action === "copy-link") {
      const url = `${location.origin}/ui/articles#article-${articleId}`;
      try {
        await navigator.clipboard.writeText(url);
        setStatus("ok", "link copied");
      } catch (_) {
        setStatus("err", "copy failed");
      }
      return;
    }

    if (action === "edit") {
      const form = detailsEl.querySelector('[data-role="editForm"]');
      if (!form) return;

      // Ensure article body loaded so textarea is populated.
      await ensureLoaded(detailsEl);

      form.style.display = form.style.display === "none" ? "block" : "none";
      return;
    }

    if (action === "cancel") {
      const form = detailsEl.querySelector('[data-role="editForm"]');
      if (form) form.style.display = "none";
      return;
    }

    if (action === "save") {
      const form = detailsEl.querySelector('[data-role="editForm"]');
      if (!form) return;
      const topic = form.querySelector('input[data-field="topic"]')?.value;
      const createdAtStr = form.querySelector('input[data-field="created_at"]')?.value;
      const article = form.querySelector('textarea[data-field="article"]')?.value;

      const bodyReq = {};
      if (topic !== undefined) bodyReq.topic = topic;
      if (article !== undefined) bodyReq.article = article;
      if (createdAtStr) bodyReq.created_at = createdAtStr;

      await requestJson("PATCH", `/v1/articles/${encodeURIComponent(articleId)}`, bodyReq);
      // Reload list to refresh topic/created_at in summary.
      await loadList();
      return;
    }

    if (action === "suspend" || action === "unsuspend") {
      await requestJson("POST", `/v1/articles/${encodeURIComponent(articleId)}:${action}`);
      await loadList();
      return;
    }

    if (action === "delete") {
      if (!confirm(`Delete article #${articleId}? This is a soft delete.`)) return;
      await requestJson("DELETE", `/v1/articles/${encodeURIComponent(articleId)}`);
      await loadList();
      return;
    }
  });
}

async function loadList() {
  const limit = Number($("limit").value || 50);
  const offset = Number($("offset").value || 0);
  const path = `/v1/articles:meta?limit=${encodeURIComponent(limit)}&offset=${encodeURIComponent(offset)}`;

  const list = await getJson(path);
  const root = $("articles");

  if (!Array.isArray(list) || list.length === 0) {
    root.innerHTML = `<div class="muted small">No stored articles found.</div>`;
    return;
  }

  root.innerHTML = list.map(articleRowHtml).join("\n");
  wireInteractions(root);

  // Hash deeplink: #article-123
  if (location.hash && location.hash.startsWith("#article-")) {
    const id = location.hash.replace("#article-", "");
    const detailsEl = root.querySelector(`details.article-item[data-article-id="${CSS.escape(id)}"]`);
    if (detailsEl) {
      detailsEl.open = true;
      detailsEl.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }
}

function init() {
  setOutput("");
  setStatus("", "idle");

  $("btnRefresh").addEventListener("click", () => {
    loadList().catch((e) => {
      setStatus("err", "error");
      setOutput({ error: String(e) });
    });
  });

  $("btnCollapseAll").addEventListener("click", () => {
    collapseAll();
  });

  loadList().catch((e) => {
    setStatus("err", "error");
    setOutput({ error: String(e) });
  });
}

document.addEventListener("DOMContentLoaded", init);
