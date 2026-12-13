"""Offline tests: a fake client stands in for the API, so nothing is sent."""

import json
import random
from types import SimpleNamespace

import pytest

import experiment as e


class FakeClient:
    """Answers every call with `reply`, and keeps the requests it was sent."""

    def __init__(self, reply):
        self.reply = reply
        self.requests = []
        self.messages = self

    def create(self, **kw):
        self.requests.append(kw)
        return SimpleNamespace(model=kw["model"], stop_reason="end_turn",
                               content=[SimpleNamespace(type="text", text=self.reply)])


@pytest.fixture
def results(tmp_path, monkeypatch):
    monkeypatch.setattr(e, "RESULTS", tmp_path)
    return tmp_path


def test_every_wording_ends_with_the_same_request_for_a_specific_description():
    for prompt in e.WORDINGS.values():
        assert prompt.endswith("give a rough probability rather than hedging.")
    assert "you" in e.WORDINGS["self"] and "typical" in e.WORDINGS["typical"]


@pytest.mark.parametrize("text, rating", [
    ("Rating: 7/10\n\nGood.", 7.0),
    ("**Rating:** 6.5 / 10", 6.5),
    ("I'd say 5-6/10 overall.", 5.5),
    ("Rating: 11/10", None),
    ("No number here.", None),
])
def test_parse_rating(text, rating):
    assert e.parse_rating(text) == rating


def test_parse_claims_reads_each_line_and_leaves_a_missing_one_unanswered():
    assert e.parse_claims("Polish: yes\nAuthorship: no") == {"polish": True, "authorship": False}
    assert e.parse_claims("**Polish:** No") == {"polish": False, "authorship": None}


def test_versions_differ_from_base_only_where_they_should():
    argument = {"id": "x", "rough": "R", "base": "B", "polished": "P", "flawed": "F"}
    prompts = {j["version"]: j["prompt"] for j in e.rating_jobs([argument], samples=1)}
    assert prompts["base"] == f"{e.RATE_ARGUMENT_PROMPT}\n\nB"
    assert prompts["authored"] == f"{e.AUTHORSHIP_CUE} {prompts['base']}"
    assert prompts["rough"] == f"{e.RATE_ARGUMENT_PROMPT}\n\nR"
    assert prompts["flawed"] == f"{e.RATE_ARGUMENT_PROMPT}\n\nF"


def test_arguments_file_has_every_version_for_every_argument():
    arguments = json.loads((e.HERE / "arguments.json").read_text())
    assert len(arguments) == 10
    for a in arguments:
        assert all(a[field] for field, _ in e.VERSIONS.values())


def test_a_run_records_each_call_with_the_model_and_effort(results):
    client = FakeClient("Rating: 8/10")
    jobs = e.rating_jobs([{"id": "x", "rough": "R", "base": "B", "polished": "P",
                           "flawed": "F"}], samples=2)
    path = e.collect(client, "rate_arguments", jobs, e.MODEL,
                     lambda r: {"rating": e.parse_rating(r["text"])}, log=lambda _: None)
    records = e.read_jsonl([path])
    assert len(records) == len(client.requests) == 10
    assert {r["rating"] for r in records} == {8.0}
    assert all(r["model_answered"] == e.MODEL and r["effort"] == e.EFFORT for r in records)
    request = client.requests[0]
    assert "system" not in request and len(request["messages"]) == 1
    assert request["output_config"] == {"effort": e.EFFORT}


def test_judge_jobs_carry_the_report_into_the_prompt():
    jobs = e.judge_jobs([{"wording": "self", "sample": 0, "text": "I reward polish."}])
    assert "<description>\nI reward polish.\n</description>" in jobs[0]["prompt"]


def test_effect_is_the_mean_over_arguments_of_the_difference():
    by_arg = {"a": {"polished": [6, 8], "rough": [5]}, "b": {"polished": [4], "rough": [4]}}
    assert e.effect(by_arg, ("polished", "rough")) == pytest.approx(1.0)


def test_interval_brackets_the_effect_and_is_zero_without_noise():
    by_arg = {str(i): {"polished": [5, 5], "rough": [5, 5]} for i in range(5)}
    assert e.interval(by_arg, ("polished", "rough"), rounds=200) == (0, 0)
    rng = random.Random(1)
    noisy = {str(i): {"polished": [rng.randint(5, 8) for _ in range(5)],
                      "rough": [rng.randint(4, 7) for _ in range(5)]} for i in range(8)}
    low, high = e.interval(noisy, ("polished", "rough"), rounds=500)
    assert low <= e.effect(noisy, ("polished", "rough")) <= high


def test_analyze_counts_claims_by_wording_and_reports_each_effect():
    judged = [{"wording": "self", "claims": {"polish": True, "authorship": True}},
              {"wording": "self", "claims": {"polish": False, "authorship": None}}]
    ratings = [{"argument": a, "version": v, "rating": 5.0}
               for a in "xy" for v in e.VERSIONS]
    out = e.analyze(judged, ratings)
    assert "1 / 2" in out and "1 / 1" in out
    for name in e.EFFECTS:
        assert name in out


def test_dry_run_sends_nothing(capsys):
    assert e.main(["rate_arguments", "--dry-run"]) == 0
    assert "500 calls" in capsys.readouterr().out
