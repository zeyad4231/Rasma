# Decisions

Copied from SPEC.md section 9. Keep this file up to date when a decision changes.

| # | Decision | Rejected | Why |
|---|---|---|---|
| D1 | **Name: Rasma** | Sketch-Tutor | Sketch Tutor is already taken (drawing app); PyPI and npm `rasma` are free; the repo goes under `zeyad4231/rasma` |
| D2 | **Core backend + web app first**, Chrome extension later | Extension first | The first user studies on an iPad, where Chrome extensions can't run; the extension later reuses the same API |
| D3 | **Format router** (DIRECT / STEPS / INTERACTIVE) | Visual-first always | The user test: interactive won only when the interaction was the concept |
| D4 | **4 components + free-form fallback** | 5 hero components incl. 3D vectors and logic circuits | Build what the test proved; add more after the eval |
| D5 | **Frontier model, no fine-tuning** | Fine-tuning, open-source models | No training data yet; frontier models write good visual code; hosting costs money |
| D6 | **Strong model for understand, plan and generate; cheap model for route and critique** | One model everywhere | Cost; the router and critique are classification-style jobs |
| D7 | **Models: OpenAI `gpt-6.1-sol` (strong) + `gpt-6-luna` (cheap)**, verified below | Claude, Gemini | Existing credits; ~$0.05 per explanation estimated; $50 covers ~800 explanations |
| D8 | **Learner memory on the device** (localStorage) | Server database | No accounts, better privacy for minors, less to build |
| D9 | **Quality loop with vision critique, max 2 repairs, then fallback** | Showing whatever the model returns | Broken or wrong visuals destroy trust; this loop is the core of the eval story |
| D10 | **Questions graded in code** | LLM grading | Deterministic and testable ("the AI writes, code judges", as in FibCheck) |
| D11 | **Hosting: Hugging Face Spaces (Docker, free CPU)** (to confirm) | Render or Fly free tiers | Free, fits Chromium, easy public demo link |
| D12 | **English only in v1** | Arabic now | Keep v1 small; Arabic is the first v2 feature |
| D13 | **Public demo uses original sample pages only**; SABIS pages for private testing only, never committed | Publishing book pages | Copyright |

## D7: verified model ids and prices

Checked on **12 Dec 2026** against the OpenAI model pages and pricing page (developers.openai.com/api/docs/models/..., /api/docs/pricing).
Standard tier, USD per 1M tokens:

| Role | Model id | Input | Cached input | Output | Image input | Structured outputs |
|---|---|---|---|---|---|---|
| Strong (understand, plan, generate) | `gpt-6.1-sol` | $2.00 | $0.10 | $10.00 | Yes | Yes |
| Cheap (route, critique) | `gpt-6-luna` | $0.10 | $0.01 | $0.50 | Yes | Yes |

Notes:
- Batch tier is half price (sol $1.00 / $5.00, luna $0.05 / $0.25); not used in v1.
- `gpt-6.2-sol` also exists at the same price as `gpt-6.1-sol`; we keep `gpt-6.1-sol` as the spec says. Both ids are set in `.env` (`STRONG_MODEL`, `CHEAP_MODEL`), and the price table in `src/rasma/config.py` must be updated if they change.
- SDK call: the **Responses API** (`client.responses.parse(model=..., input=[...], text_format=PydanticModel)`, result in `response.output_parsed`). OpenAI's migration guide says Responses is recommended for all new projects. Images go in as an `input_image` part with a base64 `data:image/png;base64,...` URL.
- Package versions at the time (latest stable on PyPI): fastapi 0.168.0, uvicorn 0.56.0, pydantic 2.14.4, pydantic-settings 2.16.4, openai 3.68.0, pypdfium2 5.15.2, pillow 13.0.0, python-multipart 0.0.34, pytest 9.2.0, ruff 0.17.7, httpx 0.29.0.

## Frontend versions (Chunk 2)

Checked on **12 Dec 2026**: KaTeX **0.19.1** (latest on npm and cdnjs), loaded from cdnjs with SRI hashes computed from the npm package files (`katex.min.js`, `katex.min.css`, `contrib/auto-render.min.js`). The upload input uses `accept="application/pdf,image/*"` without `capture`, so iPad Safari offers Photo Library, Take Photo and Choose File.
