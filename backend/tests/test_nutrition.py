from types import SimpleNamespace as NS

import pytest

from app.services import nutrition
from app.services.nutrition import ParsedItem, calc, resolve_grams, totals

FIELDS = nutrition.NUTRIENT_FIELDS


def food(**over):
    base = dict(id=1, name="Egg, whole, cooked", energy_kcal=155, protein_g=13, carbs_g=1.1, fat_g=11, fibre_g=0)
    return NS(**{**base, **over})


class FakeDB:
    def __init__(self, measures):
        self._measures = measures

    def scalars(self, _stmt):
        return NS(all=lambda: self._measures)


def measure(label, grams):
    return NS(label=label, grams=grams)


def item(name="egg", quantity=1, unit="", grams_estimate=None):
    return ParsedItem(name=name, quantity=quantity, unit=unit, grams_estimate=grams_estimate)


class TestCalc:
    def test_scales_per_100g_values(self):
        assert calc(food(), 50) == {"energy_kcal": 77.5, "protein_g": 6.5, "carbs_g": 0.6, "fat_g": 5.5, "fibre_g": 0}

    def test_zero_grams_gives_zeros(self):
        assert all(v == 0 for v in calc(food(), 0).values())

    def test_rounds_to_one_decimal(self):
        assert calc(food(energy_kcal=33.33), 100)["energy_kcal"] == 33.3

    def test_returns_all_fields(self):
        assert set(calc(food(), 10)) == set(FIELDS)


class TestTotals:
    def test_sums_each_field(self):
        rows = [NS(energy_kcal=100, protein_g=5, carbs_g=10, fat_g=2, fibre_g=1),
                NS(energy_kcal=50.5, protein_g=2.5, carbs_g=4, fat_g=0.5, fibre_g=0)]
        assert totals(rows) == {"energy_kcal": 150.5, "protein_g": 7.5, "carbs_g": 14, "fat_g": 2.5, "fibre_g": 1}

    def test_empty_is_zero(self):
        assert totals([]) == {f: 0 for f in FIELDS}

    def test_avoids_float_drift(self):
        rows = [NS(**{f: 0.1 for f in FIELDS}) for _ in range(3)]
        assert totals(rows)["energy_kcal"] == 0.3


class TestResolveGrams:
    def test_grams_are_used_directly(self):
        assert resolve_grams(FakeDB([]), food(), item(quantity=150, unit="g")) == (150, "direct")

    def test_ml_is_treated_as_grams(self):
        assert resolve_grams(FakeDB([]), None, item(name="milk", quantity=200, unit="ml")) == (200, "direct")

    def test_named_measure_scales_by_quantity(self):
        db = FakeDB([measure("1 katori", 150)])
        assert resolve_grams(db, food(name="Dal tadka"), item("dal", 2, "katori")) == (300, "measure")

    def test_bowl_uses_katori_synonym(self):
        db = FakeDB([measure("1 katori", 150)])
        assert resolve_grams(db, food(), item("dal", 1, "bowl")) == (150, "measure")

    def test_measure_label_with_count_is_per_unit(self):
        db = FakeDB([measure("2 slices", 60)])
        assert resolve_grams(db, food(), item("bread", 3, "slice")) == (90, "measure")

    def test_piece_prefers_measure_named_after_food(self):
        db = FakeDB([measure("1 cup, chopped", 120), measure("1 egg, large", 50)])
        assert resolve_grams(db, food(name="Egg, whole"), item("egg", 2, "piece")) == (100, "measure")

    def test_falls_back_to_llm_estimate(self):
        assert resolve_grams(FakeDB([]), food(), item(unit="plate", grams_estimate=250)) == (250, "estimated")

    def test_unknown_when_nothing_to_go_on(self):
        assert resolve_grams(FakeDB([]), food(), item(unit="plate")) == (None, "unknown")

    def test_no_food_still_uses_estimate(self):
        assert resolve_grams(FakeDB([]), None, item("idli", 2, "piece", 80)) == (80, "estimated")


class TestParsedItem:
    @pytest.mark.parametrize("kwargs", [{"quantity": 0}, {"quantity": -1}, {"quantity": 5001}, {"grams_estimate": 0}, {"name": ""}])
    def test_rejects_implausible_values(self, kwargs):
        with pytest.raises(ValueError):
            ParsedItem(**{"name": "egg", **kwargs})


class TestEstimateNutrition:
    FOOD = '{"foods": [{"name": "Thing", "energy_kcal": 130, "protein_g": 3, "carbs_g": 25, "fat_g": 2, "fibre_g": 1, "summary": "About 130 kcal per 100 g [1].", "source_numbers": [1]}]}'

    def run(self, monkeypatch, reply):
        monkeypatch.setattr(nutrition.llm, "chat_message", lambda *a, **k: NS(content=reply, tool_calls=None))
        monkeypatch.setattr(nutrition.llm, "chat", lambda *a, **k: reply)
        return nutrition.estimate_nutrition(None, ["thing"], user_id=1)

    def test_runs_tavily_tool_then_summarises_results(self, monkeypatch):
        calls = []
        tool = NS(id="t1", function=NS(name="tavily_search", arguments='{"query": "thing"}'),
                  model_dump=lambda **k: {"id": "t1", "type": "function", "function": {"name": "tavily_search", "arguments": '{"query": "thing"}'}})
        replies = iter([NS(content="", tool_calls=[tool]), NS(content="", tool_calls=None)])
        monkeypatch.setattr(nutrition.llm, "chat_message", lambda db, msgs, **k: next(replies))
        monkeypatch.setattr(nutrition.tavily, "search", lambda q, **k: [{"title": "T", "url": "https://x.com", "snippet": "130 kcal"}])
        monkeypatch.setattr(nutrition.llm, "chat", lambda db, msgs, **k: (calls.append(msgs), self.FOOD)[1])
        out = nutrition.estimate_nutrition(None, ["thing"], user_id=1)
        assert out["thing"].nutrients.energy_kcal == 130
        assert out["thing"].summary.startswith("About 130 kcal")
        assert out["thing"].sources[0].url == "https://x.com"
        assert "130 kcal" in calls[0][1]["content"]
        assert calls[0][0]["content"] == nutrition.ANSWER_FROM_RESULTS_PROMPT

    def test_accepts_consistent_values(self, monkeypatch):
        assert self.run(monkeypatch, self.FOOD)["thing"].nutrients.energy_kcal == 130

    def test_recalculates_energy_that_contradicts_macros(self, monkeypatch):
        reply = '{"foods": [{"name": "Thing", "energy_kcal": 900, "protein_g": 3, "carbs_g": 25, "fat_g": 2}]}'
        out = self.run(monkeypatch, reply)
        assert out["thing"].nutrients.energy_kcal == 4 * 3 + 4 * 25 + 9 * 2  # 130, from the macros
        assert out["thing"].nutrients.protein_g == 3

    def test_drops_out_of_range_values(self, monkeypatch):
        reply = '{"foods": [{"name": "Thing", "energy_kcal": 100, "protein_g": 500, "carbs_g": 0, "fat_g": 0}]}'
        assert self.run(monkeypatch, reply) == {}

    def test_malformed_json_gives_empty(self, monkeypatch):
        assert self.run(monkeypatch, "not json") == {}
