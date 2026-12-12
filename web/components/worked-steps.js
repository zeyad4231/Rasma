import { h, renderInlineMath, renderTex } from "../math.js";

// steps: [{label, math}] -> numbered steps, revealed one at a time.
export function renderWorkedSteps(steps) {
  steps = steps || [];
  const section = h("section", "block steps");
  section.append(h("h3", "block-title", "Worked example"));
  const list = h("ol", "step-list");
  const items = steps.map((s) => {
    const li = h("li", "step");
    li.append(h("div", "step-label", s.label));
    const math = h("div", "step-math");
    renderTex(math, s.math);
    li.append(math);
    renderInlineMath(li.querySelector(".step-label"));
    li.hidden = true;
    list.append(li);
    return li;
  });
  section.append(list);

  const controls = h("div", "step-controls");
  const next = h("button", "btn primary", "Show next step");
  const all = h("button", "btn secondary", "Show all");
  next.type = all.type = "button";
  controls.append(next, all);
  section.append(controls);

  let shown = 0;
  const reveal = (n) => {
    shown = Math.min(n, items.length);
    items.forEach((li, i) => (li.hidden = i >= shown));
    controls.hidden = shown >= items.length;
  };
  next.addEventListener("click", () => reveal(shown + 1));
  all.addEventListener("click", () => reveal(items.length));
  reveal(1);
  return section;
}
