"""Code checks from SPEC section 7 that apply to DIRECT and STEPS explanations.

Each check has a name (for meta.checks) and, when it fails, messages written so they can be
sent straight back to the model as feedback.
"""

import re
from dataclasses import dataclass, field

from rasma.models import Explanation, PageContent

MAX_TEXT_WORDS = 180
MAX_DEFINITION_WORDS = 30
MIN_QUESTIONS, MAX_QUESTIONS = 2, 3


@dataclass
class CheckResult:
    checks: dict[str, bool] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems

    def add(self, name: str, problems: list[str]) -> None:
        self.checks[name] = not problems
        self.problems.extend(problems)


def _words(s: str) -> int:
    return len(s.split())


def _norm(term: str) -> str:
    """'Interrupts ' and 'interrupt' compare equal."""
    t = " ".join(term.lower().split())
    return t[:-1] if t.endswith("s") else t


def explanation_text(expl: Explanation) -> str:
    """All the prose the student reads: text blocks, table cells and step labels."""
    parts: list[str] = []
    for b in expl.blocks:
        if b.kind == "text":
            parts.append(b.data.get("text", ""))
        elif b.kind == "table":
            parts += b.data.get("headers", [])
            parts += [cell for row in b.data.get("rows", []) for cell in row]
        elif b.kind == "steps":
            parts += [s.get("label", "") for s in b.data.get("steps", [])]
    return "\n".join(parts)


def text_words(expl: Explanation) -> int:
    return sum(_words(b.data.get("text", "")) for b in expl.blocks if b.kind == "text")


def check(expl: Explanation, page: PageContent) -> CheckResult:
    result = CheckResult()

    result.add(
        "definitions_present",
        [] if expl.definitions else ["The definitions list is empty: define the key terms."],
    )

    defined = {_norm(t.term) for t in expl.definitions}
    text = explanation_text(expl)
    undefined = [
        t.term
        for t in page.terms
        if _norm(t.term) not in defined
        and re.search(rf"\b{re.escape(_norm(t.term))}(s|es)?\b", text, re.IGNORECASE)
    ]
    result.add(
        "terms_defined",
        [f'The text uses the page term "{t}" but does not define it.' for t in undefined],
    )

    n = text_words(expl)
    result.add(
        "text_length",
        [f"The text has {n} words; the limit is {MAX_TEXT_WORDS}."] if n > MAX_TEXT_WORDS else [],
    )

    result.add(
        "definition_length",
        [
            f'The definition of "{t.term}" has {_words(t.definition)} words; '
            f"the limit is {MAX_DEFINITION_WORDS}."
            for t in expl.definitions
            if _words(t.definition) > MAX_DEFINITION_WORDS
        ],
    )

    q_problems: list[str] = []
    if not MIN_QUESTIONS <= len(expl.questions) <= MAX_QUESTIONS:
        q_problems.append(
            f"There are {len(expl.questions)} questions; write {MIN_QUESTIONS} to {MAX_QUESTIONS}."
        )
    for i, q in enumerate(expl.questions, start=1):
        if len(q.options) < 2:
            q_problems.append(f"Question {i} has fewer than 2 options.")
        if len({" ".join(o.lower().split()) for o in q.options}) != len(q.options):
            q_problems.append(f"Question {i} has duplicate options.")
        if not 0 <= q.answer < len(q.options):
            q_problems.append(f"Question {i} has answer index {q.answer}, which is out of range.")
    result.add("questions_valid", q_problems)

    return result
