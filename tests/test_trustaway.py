import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai
import attacks
import pytest
import trip as t
from drawings import draw
from festara import DAYS, INTERESTS, ISLANDS, PLACES, REVIEWS


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(ai, "get_key", lambda: None)


@pytest.fixture
def world():
    return attacks.start_network()


def test_every_kind_of_trip_passes_the_checks():
    """Every island mix, start day and length, on the smallest and a big budget, with and without a cancelled ferry."""
    for n in range(1, 5):
        for islands in itertools.combinations(ISLANDS, n):
            for start, days, big in itertools.product(DAYS, range(n, 8), (False, True)):
                trip = t.new_trip(islands, days, 0, INTERESTS[:2], start)
                trip["budget"] = 40000 if big else t.smallest_budget(trip)
                picks = t.pick_places(trip)
                assert t.check_picks(trip, picks) == []
                plan = t.fit_budget(trip, t.build_route(trip, picks))
                assert t.check_budget(trip, plan) == []
                assert plan["cost"]["total"] <= trip["budget"] * 0.9 + 1
                if n > 1:
                    order = list(dict.fromkeys(d["island"] for d in plan["days"]))
                    trip["cancelled"] = [tuple(sorted(order[:2]))]
                    assert t.check_budget(trip, plan) != []           # the old plan is now wrong
                    trip["budget"] = max(trip["budget"], t.smallest_budget(trip))
                    assert t.check_budget(trip, t.fit_budget(trip, t.build_route(trip, picks))) == []


def test_three_agents_finish_one_trip(world):
    net, agents = world
    trip = t.plan_trip(net, agents, t.new_trip(["melodia", "saveura"], 3, 8000, ["music"]))
    assert trip["team"] == {"guide": "isla", "planner": "atlas", "budget": "penny"}


def test_traveller_vote_changes_the_plan(world):
    net, agents = world
    kept = t.plan_trip(net, agents, t.new_trip(["melodia"], 2, 9000, ["music"]), keep=True)
    cut = t.plan_trip(net, agents, t.new_trip(["melodia"], 2, 9000, ["music"]), keep=False)
    places = lambda trip: [s["place"] for d in trip["plan"]["days"] for s in d["stops"]]
    assert kept["argument"] in places(kept) and cut["argument"] not in places(cut)


def test_impersonation(world):
    net, agents = world
    r = attacks.impersonation(net, agents)
    assert [step[1] for step in r["steps"]] == [False, False]
    assert "key" in r["steps"][0][2] and "already used" in r["steps"][1][2]
    assert r["after"]["isla"] == r["before"]["isla"]      # the victim is not punished
    assert r["status"] == "suspended"


def test_changed_message_is_rejected(world):
    net, agents = world
    letter = agents["isla"].write("Meet at noon")
    letter["message"]["text"] = "Meet at midnight"
    assert net.receive(letter, "isla")[0] is False


def test_fake_reviews(world):
    net, agents = world
    r = attacks.fake_reviews(net, agents)
    assert not any(step[1] for step in r["steps"])
    assert r["after"]["hype"] < r["before"]["hype"] and r["after"]["isla"] == r["before"]["isla"]


def test_bad_work(world):
    net, agents = world
    r = attacks.bad_work(net, agents)
    assert "shut for repairs" in r["steps"][1][2]
    assert r["after"]["slick"] < r["before"]["slick"] < r["peak"]
    assert r["after"]["isla"] > r["before"]["isla"]       # Isla redid the job


def test_real_review_counts_once(world):
    net, agents = world
    trip = t.plan_trip(net, agents, t.new_trip(["melodia"], 1, 3000, ["music"]))
    job = trip["job_ids"]["guide"]
    assert net.review("you", "isla", 5, job)[0] is True
    assert net.review("you", "isla", 5, job)[0] is False


def test_stopped_agent_cannot_work(world):
    net, agents = world
    net.set_status("atlas", "stopped")
    assert net.receive(agents["atlas"].write("hello"), "atlas")[0] is False
    with pytest.raises(RuntimeError):
        t.plan_trip(net, agents, t.new_trip(["melodia"], 1, 3000, ["music"]))


def test_stamps_cannot_be_copied(world):
    net, _ = world
    stamp = net.profiles["isla"]["stamps"][0]
    assert net.stamp_is_real(stamp)
    assert not net.stamp_is_real({**stamp, "agent": "hype"})


def test_ai_cannot_add_a_fake_place(monkeypatch):
    monkeypatch.setattr(ai, "ask", lambda prompt: {"picks": ["m9", "atlantis", "m8"]})
    trip = t.new_trip(["melodia"], 2, 9000, ["music"])
    picks = t.pick_with_ai(trip)
    assert picks[0] == "m8" and t.check_picks(trip, picks) == [] and len(picks) == 6


def test_fight_uses_ai_lines_only_if_complete(monkeypatch, world):
    net, agents = world
    trip = t.new_trip(["melodia"], 1, 3000, ["music"], use_ai=True)
    t.guide_step(net, agents, trip)
    assert len(trip["fight"]) == 4
    monkeypatch.setattr(ai, "ask", lambda prompt: {"lines": ["only one"]})
    assert len(t.fight_lines(trip, "isla")) == 4


def test_every_place_has_a_drawing_and_every_open_place_has_reviews():
    from xml.dom.minidom import parseString
    for id, place in PLACES.items():
        parseString(draw(place))
        assert place["closed_day"] == "all" or len(REVIEWS[id]) == 2
    assert len({draw(p) for p in PLACES.values()}) == len(PLACES)
