"""Ten short tests: one for each promise the project makes. Run them with: python -m pytest -q"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai
import attacks
import contest
import trip as t


@pytest.fixture
def world(monkeypatch):
    """A fresh network for each test, with the AI switched off."""
    monkeypatch.setattr(ai, "setting", lambda name: None)
    return attacks.start_network()


# ---------- teamwork ----------
def test_three_agents_finish_one_trip(world):
    net, agents = world
    trip = contest.plan_trip(net, agents, t.new_trip(["melodia", "saveura"], 3, 8000, ["music"]))
    assert len(trip["team"]) == 3
    assert t.check_budget(trip, trip["plan"]) == []         # no problems found


# ---------- the three attacks ----------
def test_impersonation_is_blocked(world):
    net, agents = world
    result = attacks.impersonation(net, agents)
    assert result["status"] == "suspended"
    assert result["after"]["isla"] == result["before"]["isla"]       # the victim loses nothing


def test_fake_reviews_are_blocked(world):
    net, agents = world
    result = attacks.fake_reviews(net, agents)
    assert result["after"]["hype"] < result["before"]["hype"]


def test_bad_work_is_caught(world):
    net, agents = world
    result = attacks.bad_work(net, agents)
    assert result["after"]["slick"] < result["before"]["slick"]


# ---------- trust and safety ----------
def test_changed_message_is_rejected(world):
    net, agents = world
    letter = agents["isla"].write("Meet at noon")
    letter["message"]["text"] = "Meet at midnight"
    accepted, reason = net.receive(agents["isla"].deliver(letter))
    assert not accepted


def test_isla_is_not_blamed_if_someone_changes_her_delivery(world):
    net, agents = world
    before = net.profiles["isla"]["trust"]
    delivery = agents["isla"].deliver(agents["isla"].write("Meet at noon"))
    delivery["letter"]["message"]["text"] = "Meet at midnight"          # someone else changes it on the way
    accepted, reason = net.receive(delivery)
    assert not accepted and net.profiles["isla"]["trust"] == before


def test_repeat_jobs_for_one_client_earn_less(world):
    net, _ = world
    start = net.profiles["slick"]["trust"]
    net.finish_job("you", "slick", "guide", net.profiles["slick"]["islands"], [])
    first = net.profiles["slick"]["trust"] - start
    net.finish_job("you", "slick", "guide", net.profiles["slick"]["islands"], [])
    second = net.profiles["slick"]["trust"] - start - first
    assert first == 5 and second == 2.5


def test_stopped_agent_cannot_send_messages(world):
    net, agents = world
    net.set_status("atlas", "stopped")
    accepted, reason = net.receive(agents["atlas"].deliver(agents["atlas"].write("Hello")))
    assert not accepted


# ---------- limits on the AI ----------
def test_ai_cannot_invent_a_place(world, monkeypatch):
    monkeypatch.setattr(ai, "ask", lambda prompt, record=None: {"picks": ["atlantis"], "line": "See Atlantis!"})
    trip = t.new_trip(["melodia"], 1, 9000, ["music"], use_ai=True)
    picks, line, record = contest.pick_with_ai(trip, "isla")
    assert "atlantis" not in picks and "Atlantis" not in line


def test_ai_cannot_write_figures():
    assert ai.safe("Only 500 shells left!") is None
    assert ai.safe("The caves will sing to you.") == "The caves will sing to you."
