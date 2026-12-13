import json

from app.llm.client import LLM, Done, Failed, Line, Reset
from app.llm.fake import FakeAnthropic
from app.llm.tasks import clean_user_text, normalise, stream_pack
from app.settings import LanguagePair

from .conftest import pack_text

PAIR = LanguagePair(target="German", learner="English")


async def collect(gen):
    return [e async for e in gen]


def pack(llm, count=3):
    return stream_pack(
        llm,
        pair=PAIR,
        level="B1-B2",
        interpreted_as="Travel: at the airport",
        situation="airport",
        count=count,
    )


async def test_valid_pack_streams_lines_then_done(tunables):
    fake = FakeAnthropic(lambda req: pack_text(3))
    events = await collect(pack(LLM(fake, tunables)))
    assert [type(e) for e in events] == [Line, Line, Line, Line, Done]
    stats = events[-1].stats
    assert stats.attempts == 1 and stats.first_line_ms is not None and stats.cost_usd > 0
    req = fake.messages.requests[0]
    assert req["model"] == "claude-haiku-5-5"
    assert req["max_tokens"] == 4000
    assert req["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "count: 3" in req["messages"][0]["content"]


async def test_stats_and_log_are_final_when_consumer_stops_at_done(tunables, caplog):
    fake = FakeAnthropic(lambda req: pack_text(3), delay=0.001)
    caplog.set_level("INFO", logger="lingo.ai")
    async for ev in pack(LLM(fake, tunables)):
        if isinstance(ev, Done):
            stats = ev.stats
            break  # like a real consumer: never resumes the generator
    assert stats.total_ms > 0 and stats.cost_usd > 0
    [record] = [r for r in caplog.records if r.name == "lingo.ai"]
    logged = json.loads(record.getMessage().split(" ", 1)[1])
    assert logged["cache"] == "miss" and logged["model"] == "claude-haiku-5-5"
    assert "Wort" not in record.getMessage()  # no message text in logs


async def test_invalid_line_retries_once_with_error_appended(tunables):
    replies = iter(["```json\n" + pack_text(3), pack_text(3)])
    fake = FakeAnthropic(lambda req: next(replies))
    events = await collect(pack(LLM(fake, tunables)))
    assert isinstance(events[0], Reset)
    assert isinstance(events[-1], Done) and events[-1].stats.attempts == 2
    second = fake.messages.requests[1]["messages"][0]["content"]
    assert "could not be used" in second and "not valid JSON" in second


async def test_wrong_item_count_retries_then_fails(tunables):
    fake = FakeAnthropic(lambda req: pack_text(2))
    events = await collect(pack(LLM(fake, tunables)))
    resets = [e for e in events if isinstance(e, Reset)]
    assert len(resets) == 1 and "expected exactly 3" in resets[0].reason
    assert isinstance(events[-1], Failed) and events[-1].reason == "invalid_output"
    assert len(fake.messages.requests) == 2


async def test_truncated_output_is_retried(tunables):
    replies = iter([(pack_text(1), "max_tokens"), pack_text(3)])
    fake = FakeAnthropic(lambda req: next(replies))
    events = await collect(pack(LLM(fake, tunables)))
    assert isinstance(events[-1], Done)


async def test_refusal_fails_without_retry(tunables):
    fake = FakeAnthropic(lambda req: ("", "refusal"))
    events = await collect(pack(LLM(fake, tunables)))
    assert isinstance(events[-1], Failed) and events[-1].reason == "refusal"
    assert len(fake.messages.requests) == 1


async def test_strong_model_pairs_route_to_sonnet(tunables):
    tunables.strong_model_pairs = [PAIR]
    fake = FakeAnthropic(lambda req: pack_text(3))
    await collect(pack(LLM(fake, tunables)))
    req = fake.messages.requests[0]
    assert req["model"] == "claude-sonnet-5-5"
    assert req["extra_body"] == {"fallbacks": "default"}


async def test_normalise_retries_and_validates(tunables):
    good = {
        "ok": True,
        "topic_slug": "travel",
        "situation_slug": None,
        "interpreted_as": "Travel",
        "reason": None,
    }
    replies = iter(["Sure! " + json.dumps(good), json.dumps(good)])
    fake = FakeAnthropic(lambda req: next(replies))
    value, stats = await normalise(LLM(fake, tunables), "Traveling\x07", None)
    assert value.topic_slug == "travel" and stats.attempts == 2
    assert "\x07" not in fake.messages.requests[0]["messages"][0]["content"]
    assert fake.messages.requests[0]["max_tokens"] == 150


def test_clean_user_text():
    assert clean_user_text("  at the\n\tairport\x00 ", 80) == "at the airport"
    assert len(clean_user_text("x" * 200, 80)) == 80
    assert clean_user_text(None, 80) == ""
