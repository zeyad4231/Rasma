import { renderDefinitionCards } from "./components/definition-cards.js";
import { renderWorkedSteps } from "./components/worked-steps.js";
import { h, renderInlineMath } from "./math.js";

const $ = (id) => document.getElementById(id);
const els = {
  start: $("start"), loading: $("loading"), result: $("result"),
  form: $("upload-form"), file: $("file"), fileLabel: $("file-label"),
  pageRow: $("page-row"), page: $("page"), explain: $("explain"), error: $("error"),
  stage: $("stage"), elapsed: $("elapsed"), newPage: $("new-page"),
  pagePane: $("page-pane"), pageImg: $("page-img"), togglePage: $("toggle-page"),
  zoomIn: $("zoom-in"), zoomOut: $("zoom-out"), explanation: $("explanation"),
};

const MAX_MB = 10;
const isPdf = (f) => f && (f.type === "application/pdf" || /\.pdf$/i.test(f.name));

function show(screen) {
  for (const s of ["start", "loading", "result"]) els[s].hidden = s !== screen;
  els.newPage.hidden = screen !== "result";
}

function showError(message) {
  show("start");
  els.error.textContent = message;
  els.error.hidden = false;
}

// ---- Start screen ----
els.file.addEventListener("change", () => {
  const f = els.file.files[0];
  els.error.hidden = true;
  els.fileLabel.textContent = f ? f.name : "Choose a PDF or image";
  els.pageRow.hidden = !isPdf(f);
  els.explain.disabled = !f;
});

els.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = els.file.files[0];
  if (!f) return;
  if (!isPdf(f) && !f.type.startsWith("image/")) {
    return showError("That file isn't a PDF or an image. Choose a PDF, PNG, JPEG or WEBP file.");
  }
  if (/heic|heif/i.test(f.type)) {
    return showError("HEIC photos aren't supported yet. Take a screenshot of the page instead, or set Camera > Formats to Most Compatible.");
  }
  if (f.size > MAX_MB * 1024 * 1024) {
    return showError(`That file is ${(f.size / 1024 / 1024).toFixed(1)} MB; the limit is ${MAX_MB} MB.`);
  }
  const body = new FormData();
  body.append("file", f);
  if (isPdf(f)) {
    const page = Number(els.page.value);
    if (!Number.isInteger(page) || page < 1) return showError("Enter a page number of 1 or more.");
    body.append("page", String(page));
  }
  await explain(body);
});

// ---- Loading ----
// One request covers both stages, so the stage text is an estimate from the elapsed time.
const WRITING_AFTER_S = 10;

async function explain(body) {
  show("loading");
  els.error.hidden = true;
  const started = Date.now();
  const tick = () => {
    const s = Math.floor((Date.now() - started) / 1000);
    els.elapsed.textContent = String(s);
    els.stage.textContent = s < WRITING_AFTER_S ? "Reading the page…" : "Writing the explanation…";
  };
  tick();
  const timer = setInterval(tick, 500);
  try {
    let res;
    try {
      res = await fetch("/explain", { method: "POST", body });
    } catch {
      return showError("Couldn't reach the Rasma server. Check that it is running and that you are on the same Wi-Fi.");
    }
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      const detail = data && typeof data.detail === "string" ? data.detail : null;
      if (res.status === 400 && detail) return showError(detail);
      const more = detail ? ` Details: ${detail}` : "";
      return showError(`Something went wrong on the server (error ${res.status}). Please try again.${more}`);
    }
    renderResult(data);
  } finally {
    clearInterval(timer);
  }
}

// ---- Result ----
let zoom = 100;
function setZoom(z) {
  zoom = Math.max(50, Math.min(300, z));
  els.pageImg.style.width = `${zoom}%`;
}
els.zoomIn.addEventListener("click", () => setZoom(zoom + 25));
els.zoomOut.addEventListener("click", () => setZoom(zoom - 25));
els.togglePage.addEventListener("click", () => {
  const collapsed = els.pagePane.classList.toggle("collapsed");
  els.togglePage.textContent = collapsed ? "Show page" : "Hide page";
  els.togglePage.setAttribute("aria-expanded", String(!collapsed));
});
els.newPage.addEventListener("click", () => {
  els.form.reset();
  els.file.dispatchEvent(new Event("change"));
  show("start");
});

function renderResult(data) {
  els.pageImg.src = `data:image/png;base64,${data.page_image_png_b64}`;
  setZoom(100);
  const ex = data.explanation;
  const root = els.explanation;
  root.replaceChildren();
  root.append(h("h2", "ex-title", ex.title));
  renderInlineMath(root.lastChild);

  for (const block of ex.blocks) {
    const el = renderBlock(block);
    if (el) root.append(el);
  }
  if (ex.questions && ex.questions.length) root.append(renderQuestions(ex.questions));
  show("result");
  root.scrollTop = 0;
  window.scrollTo(0, 0);
}

function renderBlock(block) {
  const d = block.data || {};
  switch (block.kind) {
    case "definitions": return renderDefinitionCards(d.terms);
    case "steps": return renderWorkedSteps(d.steps);
    case "text": return renderText(d.text);
    case "table": return renderTable(d);
    default: return null; // component / freeform arrive in Chunk 3
  }
}

function renderText(text) {
  const section = h("section", "block text");
  for (const para of String(text || "").split(/\n\s*\n/)) {
    if (para.trim()) section.append(h("p", "", para.trim()));
  }
  renderInlineMath(section);
  return section;
}

function renderTable({ headers = [], rows = [] }) {
  const wrap = h("section", "block table-wrap");
  const table = h("table");
  const head = h("tr");
  for (const c of headers) head.append(h("th", "", c));
  const thead = h("thead");
  thead.append(head);
  const tbody = h("tbody");
  for (const row of rows) {
    const tr = h("tr");
    for (const c of row) tr.append(h("td", "", c));
    tbody.append(tr);
  }
  table.append(thead, tbody);
  wrap.append(table);
  renderInlineMath(wrap);
  return wrap;
}

function renderQuestions(questions) {
  const section = h("section", "block questions");
  section.append(h("h3", "block-title", "Check yourself"));
  questions.forEach((q, qi) => {
    const box = h("div", "mcq");
    box.append(h("p", "mcq-q", `${qi + 1}. ${q.q}`));
    const opts = h("div", "mcq-options");
    const feedback = h("p", "mcq-feedback");
    feedback.hidden = true;
    const valid = Number.isInteger(q.answer) && q.answer >= 0 && q.answer < q.options.length;
    const buttons = q.options.map((text, oi) => {
      const b = h("button", "option", text);
      b.type = "button";
      b.addEventListener("click", () => {
        buttons.forEach((x) => (x.disabled = true));
        if (!valid) {
          feedback.textContent = "This question has no valid answer, sorry.";
        } else if (oi === q.answer) {
          b.classList.add("right");
          feedback.textContent = "Correct!";
        } else {
          b.classList.add("wrong");
          buttons[q.answer].classList.add("right");
          feedback.textContent = "Not quite. The correct answer is highlighted.";
        }
        feedback.hidden = false;
      });
      opts.append(b);
      return b;
    });
    box.append(opts, feedback);
    section.append(box);
  });
  renderInlineMath(section);
  return section;
}
