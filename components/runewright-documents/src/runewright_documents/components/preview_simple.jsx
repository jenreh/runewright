import { useMemo } from "react";

import { usePicture } from "./preview_file.js";

/* Files from older programs are not in UTF-8. */
function decode(content) {
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(content);
  } catch {
    return new TextDecoder("windows-1252").decode(content);
  }
}

export function Text({ content, zoom }) {
  const text = useMemo(() => decode(content), [content]);
  return (
    <pre className="rw-paper rw-paper-text" style={{ zoom: zoom / 100 }}>
      {text}
    </pre>
  );
}

const RULES =
  "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:";

/* The parser runs no script and loads nothing. Links are taken away, because they
 * would open another page inside the preview. */
function closed(html) {
  const page = new DOMParser().parseFromString(html, "text/html");
  for (const link of page.querySelectorAll("a, area")) {
    link.removeAttribute("href");
    link.removeAttribute("xlink:href");
  }
  const rules = page.createElement("meta");
  rules.httpEquiv = "Content-Security-Policy";
  rules.content = RULES;
  page.head.prepend(rules);
  return `<!doctype html>${page.documentElement.outerHTML}`;
}

export function WebPage({ content, name, zoom }) {
  const page = useMemo(() => closed(decode(content)), [content]);
  return (
    <iframe
      className="rw-paper rw-paper-fill"
      title={name}
      sandbox=""
      srcDoc={page}
      style={{ zoom: zoom / 100 }}
    />
  );
}

export function Picture({ content, name, zoom, wait }) {
  const blob = useMemo(() => new Blob([content]), [content]);
  const address = usePicture(blob);
  return address ? (
    <img
      className="rw-paper"
      src={address}
      alt={name}
      style={{ width: `${zoom}%`, maxWidth: "none" }}
    />
  ) : (
    wait
  );
}
