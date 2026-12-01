from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

from app.routers import ai as router
from app.schemas import AnswerIn
from app.services import nutrition, websearch

LONG = " ".join(["word"] * 60)


class TestSearch:
    def test_keeps_only_http_results_and_cleans_titles(self, monkeypatch):
        rows = [{"title": "Good [x](y)", "href": "https://a.com/p", "body": "text"},
                {"title": "JS", "href": "javascript:alert(1)", "body": ""},
                {"title": "Dup", "href": "https://a.com/p", "body": ""}]
        monkeypatch.setattr(websearch, "DDGS", lambda **k: NS(text=lambda *a, **kw: rows))
        out = websearch.search("q")
        assert [r["url"] for r in out] == ["https://a.com/p"]
        assert not any(c in out[0]["title"] for c in "[]()")

    def test_falls_through_failing_backends(self, monkeypatch):
        calls = []

        def text(q, max_results, backend):
            calls.append(backend)
            if backend != "yahoo":
                raise RuntimeError("blocked")
            return [{"title": "T", "href": "https://b.com", "body": ""}]

        monkeypatch.setattr(websearch, "DDGS", lambda **k: NS(text=text))
        assert websearch.search("q")[0]["url"] == "https://b.com"
        assert calls == ["bing", "google", "yahoo"]

    def test_disabled_returns_nothing(self, monkeypatch):
        monkeypatch.setattr(websearch.settings, "web_search_enabled", False)
        assert websearch.search("q") == []


class TestWebAnswer:
    RESULTS = [{"title": "One", "url": "https://one.com", "snippet": "s"}, {"title": "Two", "url": "https://two.com", "snippet": "s"}]

    def run(self, monkeypatch, reply, results=None):
        monkeypatch.setattr(websearch, "search", lambda q: self.RESULTS if results is None else results)
        monkeypatch.setattr(websearch.llm, "chat", lambda *a, **k: reply)
        return websearch.web_answer(None, "thing", 1)

    def test_returns_only_cited_sources(self, monkeypatch):
        out = self.run(monkeypatch, f"{LONG} [2]")
        assert [s["url"] for s in out["sources"]] == ["https://two.com"]

    def test_no_results_or_not_found_gives_none(self, monkeypatch):
        assert self.run(monkeypatch, LONG, results=[]) is None
        assert self.run(monkeypatch, "NOT_FOUND") is None


class TestAnswerRoute:
    def call(self, monkeypatch, *, known, web):
        def ai_answer(*a, **k):
            if not known:
                raise nutrition.TopicUnknown()
            return LONG

        monkeypatch.setattr(router.nutrition, "ai_answer", ai_answer)
        monkeypatch.setattr(router.websearch, "web_answer", lambda *a: web)
        return router.answer(AnswerIn(kind="exercise", query="copenhagen adduction"), NS(id=1), None)

    def test_llm_answer_has_no_sources(self, monkeypatch):
        out = self.call(monkeypatch, known=True, web=None)
        assert out.origin == "ai" and out.sources == []

    def test_unknown_topic_falls_back_to_web_with_sources(self, monkeypatch):
        out = self.call(monkeypatch, known=False, web={"text": LONG, "sources": [{"title": "One", "url": "https://one.com"}]})
        assert out.origin == "web" and out.sources[0].url == "https://one.com"

    def test_unknown_everywhere_is_404(self, monkeypatch):
        with pytest.raises(HTTPException) as e:
            self.call(monkeypatch, known=False, web=None)
        assert e.value.status_code == 404

    def test_not_known_reply_raises_topic_unknown(self, monkeypatch):
        monkeypatch.setattr(nutrition.llm, "chat", lambda *a, **k: "NOT_KNOWN")
        with pytest.raises(nutrition.TopicUnknown):
            nutrition.ai_answer(None, "exercise", "x", 1)

    def test_learn_topics_never_use_the_unknown_path(self, monkeypatch):
        monkeypatch.setattr(nutrition.llm, "chat", lambda *a, **k: "NOT_KNOWN")
        assert nutrition.ai_answer(None, "learn", "x", 1) is None
