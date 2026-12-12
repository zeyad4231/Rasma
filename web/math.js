// KaTeX helpers. Model output only ever reaches the page as textContent; KaTeX then turns
// $...$ in those text nodes into maths. If KaTeX failed to load, the raw text stays readable.

export function renderInlineMath(el) {
  if (typeof window.renderMathInElement !== "function") return;
  window.renderMathInElement(el, {
    delimiters: [
      { left: "$$", right: "$$", display: true },
      { left: "$", right: "$", display: false },
    ],
    throwOnError: false,
  });
}

export function renderTex(el, tex) {
  if (window.katex) {
    try {
      window.katex.render(tex, el, { throwOnError: false, displayMode: true });
      return;
    } catch {
      // fall through to plain text
    }
  }
  el.textContent = tex;
}

// Small helper to build elements without innerHTML.
export function h(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}
