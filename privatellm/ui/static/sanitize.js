// Minimal HTML sanitizer for rendering model output safely.
//
// This uses an allowlist of tags and a small set of attributes.
// If you need richer HTML, consider doing sanitization on the server
// and/or using a battle-tested library. For this project we keep it tiny
// and dependency-free.

// Allowed tags for article rendering.
const ALLOWED_TAGS = new Set([
  "article",
  "h1",
  "h2",
  "h3",
  "p",
  "ul",
  "ol",
  "li",
  "blockquote",
  "pre",
  "code",
  "strong",
  "em",
  "b",
  "i",
  "br",
  "hr",
  "a",
]);

// Allowed attributes per tag.
const ALLOWED_ATTR = {
  a: new Set(["href", "title", "rel", "target"]),
};

function isSafeUrl(url) {
  const s = String(url || "").trim();
  if (!s) return false;

  // Allow absolute http(s) only. Reject javascript:, data:, etc.
  return /^https?:\/\//i.test(s);
}

function sanitizeNode(node) {
  // Remove comments.
  if (node.nodeType === Node.COMMENT_NODE) {
    node.remove();
    return;
  }

  // Remove processing instructions, etc.
  if (node.nodeType !== Node.ELEMENT_NODE && node.nodeType !== Node.TEXT_NODE) {
    node.remove();
    return;
  }

  if (node.nodeType === Node.TEXT_NODE) return;

  const tag = node.tagName ? node.tagName.toLowerCase() : "";
  if (!ALLOWED_TAGS.has(tag)) {
    // Replace disallowed elements with their text content.
    const text = document.createTextNode(node.textContent || "");
    node.replaceWith(text);
    return;
  }

  // Strip all event handlers and disallowed attributes.
  const allowedForTag = ALLOWED_ATTR[tag] || new Set();
  for (const attr of Array.from(node.attributes || [])) {
    const name = attr.name.toLowerCase();
    const value = attr.value;

    // No inline event handlers ever.
    if (name.startsWith("on")) {
      node.removeAttribute(attr.name);
      continue;
    }

    // Allow data-*? For now: no.
    if (name.startsWith("data-")) {
      node.removeAttribute(attr.name);
      continue;
    }

    if (tag === "a") {
      if (!allowedForTag.has(name)) {
        node.removeAttribute(attr.name);
        continue;
      }
      if (name === "href" && !isSafeUrl(value)) {
        node.removeAttribute(attr.name);
        continue;
      }
      if (name === "target") {
        // Force safe target.
        node.setAttribute("target", "_blank");
      }
      // Force rel when linking out.
      node.setAttribute("rel", "nofollow noopener noreferrer");
      continue;
    }

    // Non-<a> tags: allow no attributes.
    node.removeAttribute(attr.name);
  }

  // Recurse into children (copy list first because we may replace/remove nodes).
  for (const child of Array.from(node.childNodes || [])) {
    sanitizeNode(child);
  }
}

// Public: sanitize an HTML string and return a safe HTML string.
function sanitizeHtml(html) {
  const tpl = document.createElement("template");
  tpl.innerHTML = String(html || "");
  for (const child of Array.from(tpl.content.childNodes || [])) {
    sanitizeNode(child);
  }
  // `template.innerHTML` is not standardized, so use wrapper.
  const wrapper = document.createElement("div");
  wrapper.appendChild(tpl.content.cloneNode(true));
  return wrapper.innerHTML;
}

// Expose globally (simple, no bundler)
window.sanitizeHtml = sanitizeHtml;
