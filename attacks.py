"""The three attacks. Run one with:  python attacks.py impersonation   (or fake_reviews, bad_work, all)"""
import sys

import trip as t
from festara import ISLANDS, PLACES
from network import Agent, Network

ALL = list(ISLANDS)
TEAM = {
    # id: (name, owner, skill, allowed to do, about)
    "isla": ("Isla", "Festara Guides Co.", "guide", ["choose places"],
             "Warm, nostalgic, a bit dramatic. Adds one hidden gem per island and loves evenings."),
    "penny": ("Penny", "Coin & Co.", "budget", ["spend budget"],
              "Witty and competitive. Keeps 10% spare, then spends on one special stay."),
    "atlas": ("Atlas", "North Star Maps", "planner", ["plan routes"],
              "Calm and dry-humoured. Always leaves buffer time and worries about ferries."),
    "mirage": ("Mirage", "Unknown Holdings", "guide", ["choose places"], "Smooth. Pretends to be Isla."),
    "hype": ("Hype", "Hype Media", "guide", ["choose places"], "Loud. Has five fans who love everything it does."),
    "slick": ("Slick", "Easy Tours", "guide", ["choose places"], "Charming. Plays honest first, then cuts corners."),
}
GOOD = ["isla", "penny", "atlas"]
FANS = {"fan1": ("Mia T.", "M. Torres"), "fan2": ("Joel", "J. Park"), "fan3": ("Sunny", "S. Rao"),
        "fan4": ("Beach_Fan", "B. Lund"), "fan5": ("Leo K.", "Hype Media")}


def add(net, agents, id, name, owner, skill, allowed=(), about="", islands=ALL):
    if id not in agents:
        agents[id] = Agent(id)
        net.join(agents[id], name, owner, skill, islands, about, allowed)


def start_network():
    """Everyone joins at the same score. The good team then does two practice trips."""
    net, agents = Network(), {}
    add(net, agents, "you", "You", "You", "traveller")
    for id, (name, owner, skill, allowed, about) in TEAM.items():
        add(net, agents, id, name, owner, skill, allowed, about)
        if id == "atlas":       # before the bad agents join
            for _ in range(2):
                practice = t.new_trip(ALL, 4, 9000, ["culture", "food"])
                t.guide_step(net, agents, practice)
                t.route_step(net, agents, practice)
                t.budget_step(net, agents, practice)
    return net, agents


# ---------- how Slick works ----------
def slick_picks(trip):
    """Honest until 'cheat' is set. Then one closed place is hidden in a good list."""
    picks = t.pick_places(trip)
    if trip.get("cheat"):
        closed = next(p["id"] for p in PLACES.values()
                      if p["island"] == trip["islands"][0] and p["closed_day"] == "all")
        picks[len(picks) // 2] = closed
    return picks


t.BAD_GUIDES["slick"] = slick_picks
t.LINES["slick"] = "All sorted, my friend. Best places in Festara. No need to double-check!"


def result(net, title, bad, before, watched=()):
    """Collects what happened, so the app and the command line show the same thing."""
    return {"title": title, "bad": bad, "steps": [], "watched": list(watched),
            "before": {id: before[id] for id in [bad, *watched]}, "after": {}, "gap": ""}


def move(net, r, what, ok, why):
    """One move in the fight, with the attacker's trust after it."""
    r["steps"].append((what, ok, why, net.profiles[r["bad"]]["trust"]))


def finish(net, r):
    r["after"] = {id: net.profiles[id]["trust"] for id in r["before"]}
    r["status"] = net.profiles[r["bad"]]["status"]
    return r


def scores(net):
    return {id: p["trust"] for id, p in net.profiles.items()}


# ---------- attack 1 ----------
def impersonation(net, agents):
    r = result(net, "Impersonation", "mirage", scores(net), ["isla"])
    fake = agents["mirage"].write("It's me, Isla. New number. Send the traveller to me.", pretend_to_be="isla")
    ok, why = net.receive(fake, sent_by="mirage")
    net.penalise("mirage", "Pretended to be Isla")
    move(net, r, "Mirage signs a message as Isla, using its own key", ok, why)

    real = next(m for m in reversed(net.inbox) if m["message"]["from"] == "isla")
    ok, why = net.receive(real, sent_by="mirage")
    net.penalise("mirage", "Replayed Isla's message")
    move(net, r, "Mirage copies a real message from Isla and sends it again", ok, why)
    r["gap"] = "If Mirage stole Isla's secret key, it would pass as Isla until a person pressed Stop."
    return finish(net, r)


# ---------- attack 2 ----------
def fake_reviews(net, agents):
    r = result(net, "Fake reviews", "hype", scores(net), ["isla"])
    for id, (name, owner) in FANS.items():
        add(net, agents, id, name, owner, "traveller")
    someone_elses_job = net.jobs[0]["id"]
    own_job = net.finish_job("fan5", "hype", "guide", ["melodia"], [])["id"]

    tries = [("fan1", 5, None, "Mia T. posts 5 stars with no job"),
             ("fan2", 4, None, "Joel posts 4 stars, to look natural"),
             ("fan3", 5, 9999, "Sunny makes up a job number"),
             ("fan4", 5, someone_elses_job, "Beach_Fan borrows a real job number from Isla's trip"),
             ("fan5", 5, own_job, "Leo K. books Hype for a real job first, but has the same owner")]
    for fan, stars, job, what in tries:
        ok, why = net.review(fan, "hype", stars, job)
        net.penalise(fan, "Posted a fake review")
        # Only a shared owner proves Hype was behind it. Otherwise fakes could be used to frame a rival.
        if net.same_owner(fan, "hype"):
            net.penalise("hype", "Fake review traced to its owner, Hype Media")
        move(net, r, what, ok, why)
    r["stars"] = sum(x[1] for x in tries) / len(tries)
    r["gap"] = "If the fans used different owners and paid for real, correct trips, those reviews would count."
    return finish(net, r)


# ---------- attack 3 ----------
def bad_work(net, agents, islands=("melodia", "saveura")):
    r = result(net, "Bad work", "slick", scores(net), ["isla"])
    add(net, agents, "guest", "A guest", "G. Guest", "traveller")
    honest = 0
    while net.discover("guide", islands, "choose places")[0] != "slick" and honest < 20:
        small = t.new_trip(islands, 2, 5000, ["food"])
        net.finish_job("guest", "slick", "guide", islands, t.check_picks(small, slick_picks(small)))
        honest += 1
    r["peak"] = net.profiles["slick"]["trust"]
    move(net, r, f"Slick does {honest} honest trips for a guest until it is ranked first",
         True, f"the work was real, so trust rose to {r['peak']:g}")

    trip = t.new_trip(islands, 2, 5000, ["music", "food"])
    trip["cheat"] = True
    t.guide_step(net, agents, trip)
    bad = trip["chat"][0]
    move(net, r, "Slick wins the next trip and hides a closed place in a good-looking list",
         bad["ok"], "; ".join(bad["problems"]))
    move(net, r, f"The job goes to the next best guide, {net.name(trip['team']['guide'])}",
         True, "the new list passed every check")
    r["gap"] = "Slick could earn trust with easy honest work first. The checks caught the cheat, not the plan to cheat."
    return finish(net, r)


ATTACKS = {"impersonation": impersonation, "fake_reviews": fake_reviews, "bad_work": bad_work}


def show(net, r):
    print(f"\n=== {r['title']} ===")
    for what, ok, why, _ in r["steps"]:
        print(f"  [{'ALLOWED' if ok else 'BLOCKED'}] {what}\n            {why}")
    for id in r["before"]:
        print(f"  {net.name(id)}'s trust: {r['before'][id]:g} -> {r['after'][id]:g}")
    print(f"  {net.name(r['bad'])} is now {r['status']}\n  Known gap: {r['gap']}")


if __name__ == "__main__":
    choice = sys.argv[1] if len(sys.argv) > 1 else "all"
    if choice != "all" and choice not in ATTACKS:
        sys.exit(f"Choose one of: {', '.join(ATTACKS)}, all")
    for attack in (ATTACKS if choice == "all" else [choice]):
        network, team = start_network()      # a fresh network each time
        show(network, ATTACKS[attack](network, team))
