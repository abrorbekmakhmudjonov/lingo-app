from app.llm.schemas import StoryCheck, StoryParagraph, StoryTitle, marked_ids, word_count
from app.llm.tasks import story_finaliser


def test_marked_ids_and_word_count():
    paras = [
        "Wir haben den Flug [[3|verpasst]]. Er [[5|steigt]] in den Bus [[5|ein]].",
        "Am [[1|Gate]] warten wir.",
    ]
    assert marked_ids(paras) == {1, 3, 5}
    assert word_count(paras) == 15


def test_story_finaliser():
    t = StoryTitle(type="title", text="T", translation="T")
    p1 = StoryParagraph(type="paragraph", n=1, text="a", translation="a")
    p2 = StoryParagraph(type="paragraph", n=2, text="b", translation="b")
    c = StoryCheck(type="check", used_ids=[1], missing_ids=[])
    fin = story_finaliser()
    assert fin([t, p1, p2, c]) is None
    assert "title" in fin([p1, c])
    assert "check" in fin([t, p1])
    assert "order" in fin([t, p2, p1, c])


def test_story_finaliser_requires_markers():
    t = StoryTitle(type="title", text="T", translation="T")
    p = StoryParagraph(type="paragraph", n=1, text="Am [[1|Gate]] und [[2|Flug]].", translation="")
    c = StoryCheck(type="check", used_ids=[1, 2, 3, 4], missing_ids=[])
    assert story_finaliser([1, 2, 3])([t, p, c]) is None  # one unmarked item is tolerated
    err = story_finaliser([1, 2, 3, 4])([t, p, c])
    assert err is not None and "[3, 4]" in err
