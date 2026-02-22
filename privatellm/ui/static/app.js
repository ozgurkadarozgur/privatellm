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

function setRequestLine(method, path) {
  $("requestLine").textContent = `${method} ${path}`;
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
  return s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderArticle(text) {
  const root = $("article");
  if (!text) {
    root.innerHTML = "<span class='muted small'>No article yet.</span>";
    return;
  }

  // New: article output is HTML. Sanitize, then render.
  const sanitizer = window.sanitizeHtml;
  if (typeof sanitizer !== "function") {
    // Fallback: render as escaped text.
    root.innerHTML = `<pre class="output">${escapeHtml(String(text))}</pre>`;
    return;
  }

  root.innerHTML = sanitizer(String(text));
}

function parseSecondaryKeywords(csv) {
  const items = csv
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  return items.length ? items : undefined;
}

async function postJson(path, body) {
  setStatus("", "loading");
  setRequestLine("POST", path);

  const startedAt = performance.now();
  const resp = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const elapsedMs = Math.round(performance.now() - startedAt);
  const contentType = resp.headers.get("content-type") || "";

  let payload;
  if (contentType.includes("application/json")) payload = await resp.json();
  else payload = await resp.text();

  setStatus(resp.ok ? "ok" : "err", `${resp.status} (${elapsedMs}ms)`);
  setOutput({ request: { path, body }, response: payload });
  if (!resp.ok) throw new Error(typeof payload === "string" ? payload : prettyJson(payload));
  return payload;
}

function buildArticleBody() {
  const topic = $("topic").value.trim();
  const primary = $("primary").value.trim();
  const secondary = parseSecondaryKeywords($("secondary").value);

  const body = { topic };
  if (primary) body.primary_keyword = primary;
  if (secondary) body.secondary_keywords = secondary;
  return body;
}

async function onGenerateKeywords() {
  const topic = $("topic").value.trim();
  if (!topic) {
    setStatus("err", "topic required");
    return;
  }
  const data = await postJson("/v1/keywords:generate", { topic });
  // Fill (still editable)
  $("primary").value = data.primary_keyword || "";
  $("secondary").value = (data.secondary_keywords || []).join(", ");
}

async function onGenerateArticle() {
  const topic = $("topic").value.trim();
  if (!topic) {
    setStatus("err", "topic required");
    return;
  }
  const body = buildArticleBody();
  const data = await postJson("/v1/articles:generate", body);
  renderArticle(data.article);
}

function init() {
  renderArticle("");
  setOutput("");

  $("btnKeywords").addEventListener("click", () => {
    onGenerateKeywords().catch((e) => {
      setStatus("err", "error");
      setOutput({ error: String(e) });
    });
  });

  $("btnArticle").addEventListener("click", () => {
    onGenerateArticle().catch((e) => {
      setStatus("err", "error");
      setOutput({ error: String(e) });
    });
  });

  $("btnClear").addEventListener("click", () => {
    setStatus("", "idle");
    $("requestLine").textContent = "";
    renderArticle("");
    setOutput("");
  });

  $("btnCopy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("output").textContent);
      setStatus("ok", "copied");
    } catch (_) {
      setStatus("err", "copy failed");
    }
  });
}

document.addEventListener("DOMContentLoaded", init);
