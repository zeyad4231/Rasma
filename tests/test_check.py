from rasma.models import MCQ, Term
from rasma.pipeline.check import check
from rasma.pipeline.generate import _to_explanation

from .conftest import CS_PAGE, direct_draft, mcqs


def run(**overrides):
    return check(_to_explanation(direct_draft(**overrides)), CS_PAGE)


def test_good_explanation_passes():
    result = run()
    assert result.ok, result.problems
    assert all(result.checks.values())


def test_empty_definitions_caught():
    result = run(definitions=[])
    assert not result.checks["definitions_present"]
    assert any("definitions list is empty" in p for p in result.problems)


def test_undefined_page_term_caught():
    result = run(text="Interrupts can come from firmware as well as hardware.")
    assert not result.checks["terms_defined"]
    assert result.problems == ['The text uses the page term "Firmware" but does not define it.']


def test_plural_of_defined_term_is_fine():
    assert run(text="Interrupts stop the CPU.").ok


def test_200_word_text_caught():
    result = run(text=" ".join(["word"] * 200))
    assert not result.checks["text_length"]
    assert "200 words; the limit is 180" in result.problems[0]


def test_35_word_definition_caught():
    long_def = Term(term="Interrupt", definition=" ".join(["word"] * 35))
    result = run(definitions=[long_def])
    assert not result.checks["definition_length"]
    assert '"Interrupt" has 35 words' in result.problems[0]


def test_duplicate_mcq_options_caught():
    dup = MCQ(q="?", options=["Yes", "yes ", "No"], answer=0, concept="Interrupts")
    result = run(questions=[dup, *mcqs(1)])
    assert not result.checks["questions_valid"]
    assert result.problems == ["Question 1 has duplicate options."]


def test_bad_answer_index_and_question_count_caught():
    bad = MCQ(q="?", options=["A", "B"], answer=2, concept="Interrupts")
    result = run(questions=[bad])
    assert "There are 1 questions; write 2 to 3." in result.problems
    assert "Question 1 has answer index 2, which is out of range." in result.problems
