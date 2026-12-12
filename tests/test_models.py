import pytest
from pydantic import ValidationError

from rasma.models import Block, Explanation, Meta, Term


def test_explanation_allows_one_main_visual_only():
    visual = Block(kind="freeform", data={})
    with pytest.raises(ValidationError, match="max is 1"):
        Explanation(
            title="t",
            definitions=[Term(term="x", definition="y")],
            blocks=[visual, visual],
            questions=[],
            meta=Meta(),
        )
