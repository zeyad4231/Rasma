import { h, renderInlineMath } from "../math.js";

// terms: [{term, definition}] -> a grid of cards, term in bold with its definition under it.
export function renderDefinitionCards(terms) {
  const section = h("section", "block definitions");
  section.append(h("h3", "block-title", "Key terms"));
  const grid = h("div", "def-grid");
  for (const t of terms || []) {
    const card = h("div", "def-card");
    card.append(h("strong", "def-term", t.term), h("p", "def-text", t.definition));
    grid.append(card);
  }
  section.append(grid);
  renderInlineMath(section);
  return section;
}
