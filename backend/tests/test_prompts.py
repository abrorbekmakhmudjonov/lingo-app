import pytest

from app.llm.prompts import PROMPT_NAMES, load_prompts


def test_all_prompts_load_and_render():
    prompts = load_prompts()
    assert set(prompts) == set(PROMPT_NAMES)
    for p in prompts.values():
        assert p.system and "{{" not in p.system  # variables never go in the system prompt
        rendered = p.render_user(**{v: "X" for v in p.variables})
        assert "{{" not in rendered and rendered.startswith("<request>")


def test_missing_variable_raises():
    with pytest.raises(KeyError):
        load_prompts()["normalise"].render_user(topic="Travel")
