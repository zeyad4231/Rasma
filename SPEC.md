# Rasma — SPEC.md

> **Rasma** (رسمة, "a drawing") is an AI tutor that explains a textbook page in the format that fits each concept: a direct explanation, worked steps, or an interactive visual. Clear definitions come first, and it checks its own visuals before showing them.

Status: v1 spec, 12 Dec 2026. Owner: Ziad Rashwan (`zeyad4231`).
Read this file and `docs/decisions.md` before every task.

---

## 1. Problem

Students learn from PDFs and e-book pages. When they get stuck, they copy the page into ChatGPT or Gemini and get back long text, or a visual only if they ask for one. They then switch back and forth between the page and the chat, and forget most of what they read.

The big assistants now draw interactive visuals (ChatGPT dynamic visuals, Claude custom visuals, Gemini simulations), and Gemini in Chrome can read the open PDF. **None of them chooses the format per concept, keeps visuals uncluttered, checks that a visual is correct before showing it, or remembers what the student keeps getting wrong.** That is the gap Rasma fills.

## 2. Evidence from the user test (11–12 Dec 2026)

One grade-11 student, 5 pages (2 maths, 3 CS), 3 versions per page, shown blind: **A** = Gemini as-is, **B** = static diagrams, **C** = interactive.

| | A: Gemini text | B: static diagrams | C: interactive |
|---|---|---|---|
| Average rating (1–5) | 3.6 | 3.2 | 3.6 |
| Favourite on | 2 pages | 1 page | 2 pages |

What the student said, and the rule each comment turns into:

| Page type | Winner | What he said | Rule for Rasma |
|---|---|---|---|
| Concept you can manipulate (+C, booting) | Interactive | "You can directly control the numbers to understand why" | Use INTERACTIVE only when moving something *is* the idea |
| Procedure (integration rules) | Static worked steps | "Shows the exact process without making it complicated" | Use STEPS for methods and calculations |
| Definitions and facts (interrupts, languages) | Direct text | "Visual clutter… no definitions" | Use DIRECT for facts; never drop definitions |

**Design rules that come from this (enforced in code, section 7):**
1. **Format router:** every concept is explained as DIRECT, STEPS or INTERACTIVE.
2. **Definitions first:** every key term is defined before any visual.
3. **No clutter:** at most one main visual per explanation and at most 3 controls, with word limits.

Caveat: this was one student in one session, so it gives direction, not proof. The study is re-run on the real pipeline (section 10).

## 3. Users and scope

- **Users:** high-school students aged 15+ (grade 11 first) and university students. Many study on an **iPad**, others on a laptop.
- **v1 subjects:** grade-11 **maths** (integration, differentiation, functions) and **computer science** (hardware, software, data representation, logic). Curriculum: SABIS grade 11, but the app works on any page in these subjects.
- **Language:** English only in v1.

### In v1
- **Web app** (works on iPad, laptop and phone): upload a PDF and pick a page, or upload a screenshot or photo of a page.
- "Explain this page" or "Explain [concept]". The student never has to choose a format.
- Format router plus subject playbooks for maths and CS.
- Renderers: DIRECT, STEPS, INTERACTIVE (4 components plus free-form code as a fallback).
- Quality loop for visuals: validate → render headless → screenshot → vision critique → repair (max 2) → fallback.
- Tutor loop: 2–3 check questions per explanation, graded in code; tap part of a visual for "explain this"; chat edits ("simpler", "another example").
- Learner memory stored **on the device** (localStorage): weak concepts and preferred formats.
- Demo runs on Ziad's OpenAI key, capped at **20 explanations per user per day**, plus a global daily spending cap.
- A public **/evals** page with the results table.

### Out of v1 (later)
Chrome extension (it reuses the same backend), Arabic, accounts and payments, more subjects, 3D scenes, AI image generation, drag-and-drop editing, mobile apps, unreadable scans.

## 4. Architecture

```mermaid
flowchart LR
  subgraph Client["Web app (browser, iPad/laptop)"]
    UP[Upload PDF / image] --> UI[Chat + explanation view]
    MEM[(Learner memory\nlocalStorage)] <--> UI
    SB[Sandboxed iframe\nfree-form visuals]
  end
  subgraph Server["FastAPI backend (Docker)"]
    API[/POST /explain\nPOST /answer\nPOST /edit/] --> G
    subgraph G["LangGraph pipeline"]
      I[ingest] --> U[understand] --> R[route] --> P[plan] --> GEN[generate]
      GEN --> C{check}
      C -- fail, tries<2 --> REP[repair] --> C
      C -- fail, tries=2 --> FB[fallback: STEPS or DIRECT]
      C -- pass --> Q[check questions]
      FB --> Q
    end
    C -.-> HL[Headless Chromium\nrender + screenshot]
    C -.-> VC[Vision critique]
    SAFE[Safety + rate limit] --> API
  end
  UI -- page + memory summary --> SAFE
  Q --> UI
  OAI[(OpenAI API)] <--> G
```

**Request flow:** the client sends the page image (and its text, for a PDF) plus a short memory summary → safety and rate-limit checks → pipeline → JSON response (an `Explanation`) → the client renders it with fixed components, or runs free-form code in the sandboxed iframe.

## 5. Components

| # | Component | Job | Notes |
|---|---|---|---|
| 1 | `ingest` | Get a page image and text | PDF: render the page to PNG and extract text with **pypdfium2**. Image: pass through and downscale to ≤1600 px. Nothing is stored after the request. |
| 2 | `understand` | Read the page | Vision LLM → `PageContent` (subject, chapter guess, concepts, key terms with definitions, examples on the page). Structured output. |
| 3 | `route` | Pick a format per concept | → `Route{concept, format: DIRECT\|STEPS\|INTERACTIVE, component?, reason}`. Cheap model plus rules from the playbook. |
| 4 | `plan` | Teaching plan | What will confuse a grade-11 student, the analogy, the order. Definitions always come first. |
| 5 | `generate` | Build the explanation | Depends on the format: DIRECT → structured blocks; STEPS → `WorkedSteps` JSON; INTERACTIVE → component + params, or free-form HTML. |
| 6 | `check` | Quality gate | (a) schema and clutter rules in code; (b) for INTERACTIVE: headless render, console errors, screenshot; (c) vision critique against a rubric (correct, labels readable, not cluttered, matches the plan). |
| 7 | `repair` | Fix a failed check | The errors and critique go back to the generator. **Max 2 tries.** |
| 8 | `fallback` | Never show a broken visual | INTERACTIVE → STEPS → DIRECT. |
| 9 | `questions` | Tutor loop | 2–3 MCQs with one correct answer and the concept each one tests. **Graded in code**, never by the LLM. |
| 10 | `edit` | Chat editing | "Simpler", "another example", "explain this part [part_id]": regenerates with the instruction and the current explanation. |
| 11 | `safety` | Protect students | Age gate (15+), moderation on input and output, off-topic refusal, rate limits, global spending cap. |
| 12 | `playbooks/` | Per-subject teaching rules | YAML: which formats suit which concept types, allowed components, examples, common misconceptions. |

### v1 component library (client, plain JS, no build step)
Chosen from the test results, not from a wish list:

| Component | Format | Proven by |
|---|---|---|
| `worked-steps` | STEPS | Integration rules page (the static version won) |
| `definition-cards` (terms plus a comparison table) | DIRECT | Interrupts and languages pages (direct text won) |
| `function-explorer` (graph, ≤2 sliders, tangent and point readout) | INTERACTIVE | +C page (interactive won) |
| `process-stepper` (boxes, wires, Next button, tap a part for info) | INTERACTIVE | Booting page (interactive won) |
| free-form HTML/JS in a sandbox | INTERACTIVE fallback | Anything the 4 components don't cover, always through the quality loop |

Every component exposes `part_id`s so a tap can send "explain this part".

## 6. Data contracts (Pydantic, summarised)

```python
class Term(BaseModel): term: str; definition: str           # ≤ 30 words
class PageContent(BaseModel):
    subject: Literal["maths","cs","other"]; chapter_guess: str | None
    concepts: list[str]; terms: list[Term]; page_examples: list[str]
class Route(BaseModel):
    concept: str; format: Literal["DIRECT","STEPS","INTERACTIVE"]
    component: Literal["worked-steps","definition-cards","function-explorer",
                       "process-stepper","freeform"] | None; reason: str
class Block(BaseModel):          # one renderable unit
    kind: Literal["text","definitions","steps","component","freeform"]
    data: dict                   # validated per kind by its own model
class Explanation(BaseModel):
    title: str; definitions: list[Term]          # required, ≥1
    blocks: list[Block]; questions: list[MCQ]    # 2–3
    meta: Meta    # format, tries, check results, cost_usd, latency_ms, model ids
class MCQ(BaseModel): q: str; options: list[str]; answer: int; concept: str
```

## 7. Rules enforced in code (not only in prompts)

| Rule | Where | Check |
|---|---|---|
| Definitions first | `check` | `Explanation.definitions` is not empty, and every term the explanation uses is defined |
| One main visual | `check` | ≤ 1 block of kind `component` or `freeform` |
| ≤ 3 controls | `check` + component schemas | Count sliders, buttons and toggles in the params; free-form code is counted in the DOM by the headless check |
| Word limits | `check` | Text ≤ 180 words per explanation; definition ≤ 30 words |
| Visual renders | `check` | No console errors; the screenshot isn't blank; it finishes within 5 s |
| Vision critique passes | `check` | Rubric score ≥ threshold (set in the eval) |
| Questions are valid | `check` | Exactly one correct answer index; options are unique |
| Sandbox | client | Free-form code runs in `<iframe sandbox="allow-scripts">` (no same-origin, no network: a CSP inside `srcdoc` sets `default-src 'none'`) |
| Rate limits | `safety` | 20 explanations per user per day (anonymous id + IP); global daily $ cap; HTTP 429 with a friendly message |
| Age gate | client + `safety` | Must confirm 15+; no names or emails collected |
| Moderation | `safety` | OpenAI moderation on the student's text input and on generated text (verify the current endpoint and price) |
| Off-topic | `route` | Non-study requests get a polite refusal and are never sent to the generator |

## 8. Tech stack

- **Python 3.12, uv, FastAPI, LangGraph, Pydantic v2**, OpenAI Python SDK (structured outputs).
- **pypdfium2** for PDF pages (permissive licence; PyMuPDF is AGPL, so avoid it).
- **Playwright (Chromium)** for headless render checks.
- Frontend: static HTML + plain JS modules served by FastAPI. **KaTeX** for maths. No framework, no build step.
- **Docker**: one image with the app and Chromium.
- Tests: **pytest** (backend), Playwright smoke tests (components); **ruff**; GitHub Actions CI on Linux (Windows for unit tests).
- `.env` holds `OPENAI_API_KEY`, `DAILY_USD_CAP`, `PER_USER_DAILY_LIMIT`. `.env` is always in `.gitignore`.

## 9. Decisions

| # | Decision | Rejected | Why |
|---|---|---|---|
| D1 | **Name: Rasma** | Sketch-Tutor | Sketch Tutor is already taken (drawing app); PyPI and npm `rasma` are free; the repo goes under `zeyad4231/rasma` |
| D2 | **Core backend + web app first**, Chrome extension later | Extension first | The first user studies on an iPad, where Chrome extensions can't run; the extension later reuses the same API |
| D3 | **Format router** (DIRECT / STEPS / INTERACTIVE) | Visual-first always | The user test: interactive won only when the interaction was the concept |
| D4 | **4 components + free-form fallback** | 5 hero components incl. 3D vectors and logic circuits | Build what the test proved; add more after the eval |
| D5 | **Frontier model, no fine-tuning** | Fine-tuning, open-source models | No training data yet; frontier models write good visual code; hosting costs money |
| D6 | **Strong model for understand, plan and generate; cheap model for route and critique** | One model everywhere | Cost; the router and critique are classification-style jobs |
| D7 | **Models: OpenAI `gpt-6.1-sol` (strong) + a `luna`-class cheap model** — verify names, vision support and prices by web search before coding | Claude, Gemini | Existing credits; ~$0.05 per explanation estimated; $50 covers ~800 explanations |
| D8 | **Learner memory on the device** (localStorage) | Server database | No accounts, better privacy for minors, less to build |
| D9 | **Quality loop with vision critique, max 2 repairs, then fallback** | Showing whatever the model returns | Broken or wrong visuals destroy trust; this loop is the core of the eval story |
| D10 | **Questions graded in code** | LLM grading | Deterministic and testable ("the AI writes, code judges", as in FibCheck) |
| D11 | **Hosting: Hugging Face Spaces (Docker, free CPU)** — confirm | Render or Fly free tiers | Free, fits Chromium, easy public demo link |
| D12 | **English only in v1** | Arabic now | Keep v1 small; Arabic is the first v2 feature |
| D13 | **Public demo uses original sample pages only**; SABIS pages for private testing only, never committed | Publishing book pages | Copyright |

## 10. Evaluation plan

**Eval sets**
- **Public set (in repo):** 20 original sample pages written for this project (10 maths, 10 CS), each labelled with its concepts and the *expected format* per concept.
- **Private set (never committed):** 10 SABIS pages; only aggregate numbers are published.

**Automatic metrics (`evals/run.py`, results written to `evals/results.json` and shown on /evals)**

| Metric | How |
|---|---|
| Render success, first try / after repair / fallback rate | From `check` meta |
| Rule compliance (definitions, clutter, word limits) | From `check` |
| Router accuracy | Predicted format vs labelled expected format |
| Vision-critique pass rate | From `check` |
| Factual correctness | LLM judge on every item + Ziad spot-checks 20% (report both, and how often they agree) |
| Cost and latency per explanation | From meta (p50 / p95) |

**Baselines (same pages):** (1) Gemini/GPT-style single-prompt text answer; (2) Rasma without the router (always INTERACTIVE); (3) Rasma without repair (show the first try).

**Human study (repeat of the 11 Dec test):** the brother plus 2–4 more students; real Rasma output vs Gemini as-is; ratings, favourite, quiz. Reported honestly as a small user study, not statistics.

**Headline for the README and CV:** render success after repair, router accuracy, rule compliance, cost per explanation, plus the human-study result, all next to the baselines.

## 11. Repo layout

```
rasma/
├─ SPEC.md
├─ README.md
├─ docs/decisions.md            # D1–D13, kept up to date
├─ pyproject.toml  uv.lock  Dockerfile  .env.example  .gitignore
├─ src/rasma/
│  ├─ api.py                    # FastAPI routes + static files
│  ├─ config.py                 # env settings, model ids
│  ├─ models.py                 # Pydantic contracts
│  ├─ llm.py                    # OpenAI client wrapper, cost tracking
│  ├─ safety.py                 # moderation, age gate, rate limits, $ cap
│  ├─ pipeline/
│  │  ├─ graph.py               # LangGraph wiring
│  │  ├─ ingest.py understand.py route.py plan.py generate.py
│  │  ├─ check.py repair.py questions.py edit.py
│  │  └─ render_check.py        # Playwright headless render + screenshot
│  ├─ playbooks/maths.yaml cs.yaml
│  └─ prompts/*.md
├─ web/
│  ├─ index.html app.js styles.css
│  ├─ components/worked-steps.js definition-cards.js
│  │             function-explorer.js process-stepper.js
│  └─ sandbox.html              # host page for free-form visuals
├─ evals/
│  ├─ pages/                    # 20 original sample pages (PNG + labels.json)
│  ├─ run.py  baselines.py  results.json
└─ tests/                       # pytest + Playwright smoke tests
```

## 12. Build plan (chunks follow the data flow)

Each chunk gets one Claude Code prompt: plan mode, tests, ruff + pytest green, commit (no push), then Ziad pushes and CI must pass.

| Chunk | Dates | Content | Done when |
|---|---|---|---|
| 0 | 13 Dec | Repo, uv project, `docs/decisions.md`, CI, `.env.example`, Dockerfile skeleton | CI green on an empty test |
| 1 | 13–14 Dec | `models.py`, `llm.py`, `ingest`, `understand`, `/explain` returning `PageContent` | A real page screenshot returns correct terms and concepts |
| 2 | 15–16 Dec | Web app: upload, chat view, DIRECT + STEPS renderers, `worked-steps`, `definition-cards`, KaTeX | An explanation for a maths page renders on iPad Safari |
| 3 | 17–18 Dec | `route`, `plan`, `generate` for all formats, `function-explorer`, `process-stepper`, sandbox, `check` + `repair` + `fallback`, headless render | All 3 formats work end to end; a broken free-form visual is repaired or falls back |
| 4 | 19–20 Dec | Tutor loop (questions, tap a part, chat edits), learner memory, safety, rate limits, $ cap | Brother can use it alone for 15 minutes without errors |
| 5 | 21 Dec | **Live end-to-end test** with the brother on new pages; fix the bugs it finds | Bug list closed |
| 6 | 22–23 Dec | Eval sets, `evals/run.py`, baselines, /evals page, human study | Results table filled, caveats written |
| 7 | 24–26 Dec | Deploy (HF Spaces), README (problem, GIF, quick start, how it works, results, limitations), MIT licence, release, CV bullets | Public demo link works on an iPad |

## 13. Definition of done (v1)

- [ ] Upload a PDF page or screenshot on an iPad → an explanation in the right format in < 30 s (p50), < 60 s (p95).
- [ ] All three formats render; no broken visual is ever shown (fallback works).
- [ ] Every rule in section 7 has a test.
- [ ] Questions are graded in code; weak concepts are remembered on the device and used in the next explanation.
- [ ] Safety: age gate, moderation, off-topic refusal, rate limits and $ cap are tested.
- [ ] Eval: results table with baselines and caveats, on /evals and in the README.
- [ ] 100% of tests pass; ruff clean; CI green; Docker image builds.
- [ ] Deployed demo with original sample pages; no book pages in the repo.
- [ ] README with demo GIF, MIT licence, GitHub release v0.1.0.

## 14. Risks

| Risk | Mitigation |
|---|---|
| Free-form visuals are slow (20–60 s) | Prefer components; stream a "drawing…" state; only use free-form when the router asks for it |
| Vision critique is too lenient or too strict | Calibrate the threshold on the public eval set; report the agreement with Ziad's checks |
| Cost overrun | Per-user and global caps; cheap model for routing and critique; cost logged per request |
| Google ships a "visual mode" in Chrome | The edge is the router, the clutter rules, the published eval and the tutor memory, not visuals alone |
| The headless browser is heavy on free hosting | One Chromium per process, reused; hard 5 s timeout; fall back to schema-only checks if Chromium is unavailable |

## 15. Deep-dive later (after applying)
LangGraph state and edges · how the vision critique rubric works · sandbox/CSP details · KaTeX rendering · pypdfium2 page rendering · calibrating the eval threshold.
