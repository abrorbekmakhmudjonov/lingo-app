import json

import pytest

from app.llm.ndjson import LineError, LineSplitter, adapter_validator, parse_line
from app.llm.schemas import PACK_LINE, PackItem, PackMeta

from .conftest import META, item


def test_splitter_handles_lines_split_across_chunks():
    s = LineSplitter()
    out = s.feed('{"a":') + s.feed('1}\n{"b"') + s.feed(':2}\n\n  \n{"c":3}')
    assert out == ['{"a":1}', '{"b":2}']
    assert s.flush() == ['{"c":3}']
    assert s.flush() == []


def test_parse_line_dispatches_on_type():
    v = adapter_validator(PACK_LINE)
    assert isinstance(parse_line(json.dumps(META), v, 1), PackMeta)
    assert isinstance(parse_line(json.dumps(item(1)), v, 2), PackItem)


def test_invalid_json_and_schema_errors_are_line_errors():
    v = adapter_validator(PACK_LINE)
    with pytest.raises(LineError, match="not valid JSON"):
        parse_line("```json", v, 1)
    with pytest.raises(LineError, match="schema error: .*kind"):
        parse_line(json.dumps(item(1) | {"kind": "sentence"}), v, 3)
    with pytest.raises(LineError):
        parse_line(json.dumps(item(1) | {"surprise": 1}), v, 3)
