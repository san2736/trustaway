import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai
import attacks
import contest as c
import pytest
import trip as t
from drawings import draw
from festara import DAYS, INTERESTS, ISLANDS, PLACES, REVIEWS


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(ai, "setting", lambda name: None)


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
                for guide, planner, budget in [("isla", "atlas", "penny"), ("blaze", "turbo", "lux")]:
                    picks = t.pick_places(trip, guide)
                    assert t.check_picks(trip, picks) == []
                    plan = t.fit_budget(trip, t.build_route(trip, picks, planner), style=budget)
                    assert t.check_budget(trip, plan) == []
                    assert plan["cost"]["total"] <= trip["budget"] * (0.97 if budget == "lux" else 0.9) + 1
                    if n > 1:
                        order = list(dict.fromkeys(d["island"] for d in plan["days"]))
                        storm = {**trip, "cancelled": [tuple(sorted(order[:2]))]}
                        assert t.check_budget(storm, plan) != []          # the old plan is now wrong
                        storm["budget"] = max(trip["budget"], t.smallest_budget(storm))
                        assert t.check_budget(storm, t.fit_budget(storm, t.build_route(storm, picks, planner), style=budget)) == []


def test_three_agents_finish_one_trip(world):
    net, agents = world
    trip = c.plan_trip(net, agents, t.new_trip(["melodia", "saveura"], 3, 8000, ["music"], vibe="Hidden gems", pace="Relaxed", money="Save"))
    assert trip["team"] == {"guide": "isla", "planner": "atlas", "budget": "penny"}


def test_team_vote_and_overruling(world):
    net, agents = world
    trip = t.new_trip(["melodia", "saveura"], 3, 9000, ["music"])
    c.plan_trip(net, agents, trip)
    vote = trip["vote"]
    assert len(vote["votes"]) == 3
    places = [s["place"] for d in trip["plan"]["days"] for s in d["stops"]]
    assert (vote["place"] in places) == vote["keep"]


def test_cutting_a_place_changes_nothing_else(world):
    net, agents = world
    trip = t.new_trip(["melodia", "saveura"], 3, 9000, ["music"], money="Treat me")
    c.guide_step(net, agents, trip); c.route_step(net, agents, trip); c.budget_step(net, agents, trip)
    before = {id: net.profiles[id]["trust"] for id in trip["team"].values()}
    c.team_talk(net, trip)
    old = trip["plan"]
    assert before == {id: net.profiles[id]["trust"] for id in trip["team"].values()}       # no trust before the final check
    c.wrap_up(net, agents, trip, keep=False)
    new, cut = trip["plan"], trip["vote"]["place"]
    places = lambda p: [(s["place"], s["start"]) for d in p["days"] for s in d["stops"]]
    assert places(new) == [x for x in places(old) if x[0] != cut] and new["stays"] == old["stays"]
    assert f"{new['cost']['total']:,}" in trip["chat"][-1]["text"] and len(trip["changes"]) == 2
    assert all(net.profiles[id]["trust"] > before[id] for id in before)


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
    assert net.receive(agents["isla"].deliver(letter))[0] is False


def test_fake_reviews(world):
    net, agents = world
    r = attacks.fake_reviews(net, agents)
    assert not any(step[1] for step in r["steps"])
    assert r["after"]["hype"] < r["before"]["hype"] and r["after"]["isla"] == r["before"]["isla"]
    assert r["status"] == "suspended"


def test_bad_work(world):
    net, agents = world
    r = attacks.bad_work(net, agents)
    assert [s for s in r["steps"] if s[1] is False and "shut for repairs" in s[2]]
    assert r["after"]["slick"] < r["before"]["slick"] < r["peak"]
    assert any(r["after"][id] > r["before"][id] for id in ("isla", "blaze"))       # an honest guide redid the job


def test_real_review_counts_once(world):
    net, agents = world
    trip = c.plan_trip(net, agents, t.new_trip(["melodia"], 1, 3000, ["music"]))
    job = trip["job_ids"]["guide"]
    assert net.review("you", "isla", 5, job)[0] is True
    assert net.review("you", "isla", 5, job)[0] is False


def test_stopped_agent_cannot_work(world):
    net, agents = world
    net.set_status("atlas", "stopped")
    assert net.receive(agents["atlas"].deliver(agents["atlas"].write("hello")))[0] is False
    trip = c.plan_trip(net, agents, t.new_trip(["melodia"], 1, 3000, ["music"]))
    assert trip["team"]["planner"] == "turbo"               # the rival takes over
    net.set_status("turbo", "stopped")
    with pytest.raises(RuntimeError):
        c.plan_trip(net, agents, t.new_trip(["melodia"], 1, 3000, ["music"]))


def test_stamps_cannot_be_copied(world):
    net, _ = world
    stamp = net.profiles["isla"]["stamps"][0]
    assert net.stamp_is_real(stamp)
    assert not net.stamp_is_real({**stamp, "agent": "hype"})


def test_ai_cannot_add_a_fake_place(monkeypatch):
    monkeypatch.setattr(ai, "ask", lambda prompt, record=None: {"picks": ["m9", "atlantis", "m8"], "line": "See Atlantis!"})
    trip = t.new_trip(["melodia"], 1, 9000, ["music"], use_ai=True)
    picks, line, _ = c.pick_with_ai(trip, "isla")
    assert picks[0] == "m8" and t.check_picks(trip, picks) == [] and len(picks) == 4
    assert "Atlantis" not in line


def test_every_place_has_a_drawing_and_every_open_place_has_reviews():
    from xml.dom.minidom import parseString
    for id, place in PLACES.items():
        parseString(draw(place))
        assert place["closed_day"] == "all" or len(REVIEWS[id]) == 2
    assert len({draw(p) for p in PLACES.values()}) == len(PLACES)


def test_app_survives_a_page_left_open_from_an_old_version():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py"), default_timeout=20)
    app.session_state["net"], app.session_state["agents"] = attacks.start_network()   # no tour, page or reviews
    app.run()
    assert not app.exception


def test_vouching_rules(world):
    net, agents = world
    assert "penny" in net.vouchers("isla")                          # two practice trips together
    assert net.vouch("penny", "isla", "")[1] == "already vouched"
    assert "never finished a trip" in net.vouch("isla", "slick", "")[1]
    assert "needs 50 trust" in net.vouch("hype", "slick", "")[1]


def test_voucher_pays_when_a_friend_cheats(world):
    net, agents = world
    before = net.profiles["penny"]["trust"]
    net.finish_together(["penny", "slick"])
    assert net.vouch("penny", "slick", "He seems nice.")[0]
    net.penalise("slick", "Bad work")
    assert net.profiles["penny"]["trust"] == before - 5
    assert net.vouchers("slick") == []


def test_trust_is_local_but_cheating_hurts_everywhere(world):
    net, agents = world
    net.finish_job("you", "slick", "guide", ["melodia"], [])
    local = net.profiles["slick"]["local"]
    assert local["melodia"] == 45 and local["velocita"] == 40
    net.finish_job("you", "slick", "guide", ["melodia"], ["bad"])
    assert net.profiles["slick"]["status"] == "suspended"
    assert net.profiles["slick"]["local"] == {"melodia": 22.5, "saveura": 20, "luminara": 20, "velocita": 20}


def test_repeat_jobs_for_one_client_earn_less(world):
    net, agents = world
    gains = []
    for _ in range(3):
        before = net.profiles["slick"]["local"]["melodia"]
        net.finish_job("you", "slick", "guide", ["melodia"], [])
        gains.append(round(net.profiles["slick"]["local"]["melodia"] - before, 1))
    assert gains == [5, 2.5, 1.7]


@pytest.mark.parametrize("vibe, pace, money, team", [
    ("Hidden gems", "Relaxed", "Save", ["isla", "atlas", "penny"]),
    ("Big thrills", "Packed", "Treat me", ["blaze", "turbo", "lux"])])
def test_different_travellers_get_different_winners(world, vibe, pace, money, team):
    net, agents = world
    trip = t.new_trip(["velocita", "melodia"], 3, 12000, ["thrills"] if vibe == "Big thrills" else ["culture"], vibe=vibe, pace=pace, money=money)
    c.plan_trip(net, agents, trip)
    assert list(trip["team"].values()) == team


def test_network_learns_from_your_choices(world):
    net, agents = world
    recommended = []
    for _ in range(4):          # asks for a packed trip, but always hires Atlas
        trip = t.new_trip(["melodia", "saveura"], 3, 9000, ["food"], pace="Packed", you_decide=True)
        c.guide_step(net, agents, trip)
        c.choose(net, trip, "isla")
        c.route_step(net, agents, trip)
        recommended.append(trip["contest"]["entries"][0]["id"])
        c.choose(net, trip, "atlas")
    assert recommended[0] == "turbo" and recommended[-1] == "atlas"


def test_no_preference_gives_nobody_a_head_start():
    from itertools import combinations
    winners = set()
    for interests in combinations(INTERESTS, 2):
        net, agents = attacks.start_network()
        winners |= set(c.plan_trip(net, agents, t.new_trip(["melodia", "velocita", "luminara"], 4, 12000, interests))["team"].values())
    assert winners == {"isla", "blaze", "atlas", "turbo", "penny", "lux"}


def test_agents_do_not_thank_themselves(monkeypatch, world):
    net, agents = world
    trip = t.new_trip(["melodia"], 1, 3000, ["music"], use_ai=True)
    trip["team"] = {"guide": "blaze", "planner": "turbo", "budget": "lux"}
    monkeypatch.setattr(ai, "ask", lambda prompt, record=None: {"lux": "Thank you, Blaze and Lux!", "turbo": "Zoom! Thanks, Blaze and Lux!"})
    posts = c.write_posts(net, trip)
    assert "Turbo" in posts["lux"] and posts["turbo"].startswith("Zoom")


def test_a_forged_delivery_blames_nobody(world):
    net, agents = world
    delivery = {**agents["mirage"].deliver(agents["mirage"].write("hi", pretend_to_be="isla")), "carrier": "atlas"}
    before = net.profiles["atlas"]["trust"]
    assert net.receive(delivery) == (False, "unknown carrier") and net.profiles["atlas"]["trust"] == before


def test_trust_can_beat_a_better_plan():
    best, other = attacks.trust_test()["entries"]
    assert best["id"] == "isla" and other["fit"] > best["fit"] and other["trust"] < best["trust"]


def test_shortlist_explains_everyone(world):
    net, _ = world
    net.penalise("mirage", "test")
    rows = net.screen("guide", ["melodia"], "choose places")
    assert len(rows) == 5 and sum(r["in"] for r in rows) == 2
    assert next(r for r in rows if r["id"] == "mirage")["why"] == "suspended"


def test_ai_lines_with_figures_are_rejected():
    for bad in ["8,650 shells remaining!", "Only nine percent of the budget", "Half off, darling", "", None, 7]:
        assert ai.safe(bad) is None
    assert ai.safe("Darling, that view is divine!")


def test_every_number_is_written_by_code(monkeypatch, world):
    net, agents = world
    monkeypatch.setattr(ai, "ask", lambda prompt, record=None: {"line": "8,650 shells remaining!", "picks": []})
    trip = t.new_trip(["melodia", "saveura"], 3, 9000, ["music"], use_ai=True)
    for step, job in [(c.guide_step, "guide"), (c.route_step, "planner"), (c.budget_step, "budget")]:
        step(net, agents, trip)
        assert all("8,650" not in e["line"] for e in trip["contest"]["entries"])
        if job == "budget":
            for e in trip["contest"]["entries"]:
                left = trip["budget"] - e["work"]["cost"]["total"]
                assert f"{left:,} of your 9,000 are left" in e["line"]
        c.choose(net, trip, trip["contest"]["entries"][0]["id"])


def test_no_plan_has_an_empty_day_and_relaxed_days_end_by_ten():
    for islands in (["saveura"], ["melodia", "velocita"], list(ISLANDS)):
        for start, days, pace in itertools.product(DAYS, range(len(islands), 8), ("Relaxed", "Packed")):
            trip = t.new_trip(islands, days, 9000, ["nightlife"], start, pace=pace)
            for guide, planner in itertools.product(("isla", "blaze"), ("atlas", "turbo")):
                route = t.build_route(trip, t.pick_places(trip, guide), planner)
                assert t.check_route(trip, route) + [d for d in route if not d["stops"]] == []
                assert pace == "Packed" or all(s["end"] <= 22 for d in route for s in d["stops"])


def test_one_star_takes_back_a_whole_job(world):
    net, agents = world
    job = net.finish_job("you", "isla", "guide", ["melodia"], [])
    before = net.profiles["isla"]["local"]["melodia"]
    net.review("you", "isla", 1, job["id"])
    assert net.profiles["isla"]["local"]["melodia"] == before - 5


def test_caught_cheats_get_no_curiosity_bonus():
    slick = next(e for e in attacks.trust_test()["entries"] if e["id"] == "slick")
    assert slick["parts"]["Learned"] == 0


def test_random_ai_answers_never_break_a_trip_or_punish_honest_agents(monkeypatch):
    import random
    dice = random.Random(1)
    junk = ["atlantis", "m9", 7, None, ["m1"]]

    def random_answer(prompt, record=None):
        if dice.random() < 0.15:
            return None
        picks = dice.sample([*PLACES, *junk], dice.randrange(0, 20))
        return {"picks": picks if dice.random() < 0.9 else "m1", "line": dice.choice(["Hello!", "9,999 shells left!", 5, None, "See the Lava Slide!"]),
                "choice": dice.choice([1, 2, 3, 9, 0, "2", None]), **{id: dice.choice(["Wonderful!", "Just nine shells!", 3]) for id in ("isla", "blaze", "atlas", "turbo", "penny", "lux")}}

    monkeypatch.setattr(ai, "ask", random_answer)
    for _ in range(300):
        net, agents = attacks.start_network()
        islands = dice.sample(list(ISLANDS), dice.randrange(1, 5))
        trip = t.new_trip(islands, dice.randrange(len(islands), 8), 0, dice.sample(INTERESTS, dice.randrange(0, 4)), dice.choice(DAYS), use_ai=True,
                          vibe=dice.choice([None, "Hidden gems", "Big thrills"]), pace=dice.choice([None, "Relaxed", "Packed"]), money=dice.choice([None, "Save", "Treat me"]))
        trip["budget"] = t.smallest_budget(trip) + dice.randrange(0, 9000)

        def hire(step):
            step(net, agents, trip)
            if trip["contest"]:
                c.choose(net, trip, dice.choice(trip["contest"]["entries"])["id"])
        for step in (c.guide_step, c.route_step, c.budget_step):
            hire(step)
        c.team_talk(net, trip)
        c.wrap_up(net, agents, trip, dice.random() < 0.5)
        if len(islands) > 1:
            c.cancel_ferry(net, trip)
            hire(c.route_step)
            hire(c.budget_step)
            c.wrap_up(net, agents, trip)
        assert t.check_budget(trip, trip["plan"]) == []
        assert all(net.profiles[id]["status"] == "active" for id in attacks.GOOD)


def test_second_model_steps_in_when_the_first_fails(monkeypatch):
    tried = []

    class Reply:
        def __init__(self, model): self.model = model
        def raise_for_status(self):
            if "lite" in self.model: raise RuntimeError("free limit reached")
        def json(self): return {"candidates": [{"content": {"parts": [{"text": '{"line": "Hi"}'}]}}]}

    monkeypatch.setattr(ai, "setting", lambda name: "test-key" if name == "GEMINI_API_KEY" else None)
    monkeypatch.setattr(ai.requests, "post", lambda url, **rest: tried.append(url) or Reply(url))
    assert ai.ask("hello") == {"line": "Hi"} and len(tried) == 2 and "gemini-3.5-flash" in ai.STATUS["last"]


def test_ai_really_chooses_between_valid_plans(monkeypatch, world):
    net, agents = world
    seen = {}
    for choice in (1, 2):
        monkeypatch.setattr(ai, "ask", lambda prompt, record=None: {"choice": choice, "line": "This one!"})
        trip = t.new_trip(["melodia", "saveura", "luminara"], 4, 12000, ["music"], use_ai=True)
        trip["picks"], trip["team"] = t.pick_places(trip), {"guide": "isla"}
        c.route_step(net, agents, trip)
        entries = {e["id"]: e for e in trip["contest"]["entries"]}
        assert len(entries["atlas"]["ai"]["options"]) >= 2 and "This one!" in entries["atlas"]["line"]
        seen[choice] = entries["atlas"]["work"]
    assert seen[1] != seen[2]


def test_unkind_lines_are_rejected():
    for bad in ["That is financial suicide, not a vacation!", "This will kill the budget", "A crazy plan"]:
        assert ai.safe(bad) is None
    assert ai.safe("The ferry waits for nobody, so let us be early.")


def test_judge_can_send_a_real_message_but_not_a_changed_or_copied_one(world):
    net, agents = world
    attacks.add(net, agents, "tester", "Judge", "The judge", "traveller", islands=())
    send = lambda letter: net.receive(agents["tester"].deliver(letter))
    letter = agents["isla"].write("Meet at Tidal Stage.")
    assert send({**letter, "message": {**letter["message"], "text": "Meet at Tidal Stage!"}})[0] is False
    assert send({**letter, "signature": "not even hex"})[0] is False
    assert send(letter)[0] is True and send(letter)[0] is False
    assert net.profiles["isla"]["trust"] == 50


def test_a_good_line_survives_when_the_ai_picks_a_place_on_the_wrong_island(monkeypatch):
    trip = t.new_trip(["melodia"], 1, 3000, ["music"], use_ai=True)
    asked = []
    def fake(prompt, record=None):
        asked.append(prompt)
        record.update(model="test", seconds=1, prompt=prompt, reply="{}")
        return {"picks": ["m4", "v1"], "line": "Whistling Caves will sing to you."}
    monkeypatch.setattr(ai, "ask", fake)
    picks, line, record = c.pick_with_ai(trip, "isla")
    assert "on Melodia" in asked[0] and "v1" not in picks and "m4" in picks
    assert line == "Whistling Caves will sing to you." and record["own_line"]
