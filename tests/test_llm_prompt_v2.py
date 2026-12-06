from src.item_parser import llm_parser as lp


def test_prompt_version_was_bumped():
    assert lp.PROMPT_VERSION != "v1"


def test_prompt_contains_every_example():
    prompt = lp.build_prompt(["ITEM 1.00"])
    assert len(lp._EXAMPLES) == 6
    for number in range(1, len(lp._EXAMPLES) + 1):
        assert f"Example {number} input:" in prompt
    assert prompt.rstrip().endswith("Receipt output:")


def test_example_answers_follow_the_rules():
    for lines, answer in lp._EXAMPLES:
        printed = lp._printed_amounts(lines)
        assert all(total in printed for _, _, total in answer)  # every amount is printed in the example
        items = [{"name": n, "quantity": q, "line_total": t} for n, q, t in answer]
        assert lp._names_come_from_text(items, lines)  # no invented words