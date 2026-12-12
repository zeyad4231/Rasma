import pytest
from pydantic import ValidationError

from rasma.models import MCQ, Term


def test_definition_over_30_words_rejected():
    with pytest.raises(ValidationError, match="max is 30"):
        Term(term="x", definition=" ".join(["word"] * 40))


def test_definition_of_30_words_ok():
    Term(term="x", definition=" ".join(["word"] * 30))


def test_mcq_duplicate_options_rejected():
    with pytest.raises(ValidationError, match="unique"):
        MCQ(q="2+2?", options=["4", "4", "5"], answer=0, concept="addition")


@pytest.mark.parametrize("answer", [3, -1])
def test_mcq_answer_out_of_range_rejected(answer):
    with pytest.raises(ValidationError, match="out of range"):
        MCQ(q="2+2?", options=["3", "4", "5"], answer=answer, concept="addition")


def test_valid_mcq():
    assert MCQ(q="2+2?", options=["3", "4", "5"], answer=1, concept="addition").answer == 1
