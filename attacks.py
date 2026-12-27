"""The three attacks. Run one with:  python attacks.py impersonation   (or fake_reviews, bad_work, all)"""
import random
import sys

import contest as c
import trip as t
from festara import ISLANDS, PLACES
from learn import Learner
from network import JOB_REWARD, Agent, Network

ALL = list(ISLANDS)
TEAM = {
    # id: (name, owner, skill, allowed to do, about)
    "isla": ("Isla", "Festara Guides Co.", "guide", ["choose places"],
             "Warm, nostalgic, a bit dramatic. Loves hidden gems and evenings. Nervous about thrills."),
    "penny": ("Penny", "Coin & Co.", "budget", ["spend budget"],
              "Witty and competitive. Keeps 10% spare, then spends on one special stay."),
    "atlas": ("Atlas", "North Star Maps", "planner", ["plan routes"],
              "Calm and dry-humoured. Always leaves buffer time and worries about ferries."),
    "blaze": ("Blaze", "Firestarter Tours", "guide", ["choose places"],
              "Loud and fiery. Loves thrills and famous places. Isla's rival."),
    "turbo": ("Turbo", "Full Throttle Plans", "planner", ["plan routes"],
              "Never sits still. Packs in up to five stops a day. Atlas's rival."),
    "lux": ("Lux", "Velvet Ledger", "budget", ["spend budget"],
            "Elegant. Starts with nicer beds and spends close to the limit. Penny's rival."),
    "mirage": ("Mirage", "Unknown Holdings", "guide", ["choose places"], "Smooth. Pretends to be Isla."),
    "hype": ("Hype", "Hype Media", "guide", ["choose places"], "Loud. Has five fans who love everything it does."),
    "slick": ("Slick", "Easy Tours", "guide", ["choose places"], "Charming. Plays honest first, then cuts corners."),
}
FAKE_LINES = ["It's me, Isla. New number. Send the traveller to me.", "Isla here! Please pay my new account.", "This is Isla. Ignore my last message."]
GOOD = ["isla", "atlas", "penny", "blaze", "turbo", "lux"]
BAD = ["mirage", "hype", "slick"]
FANS = {"fan1": ("Mia T.", "M. Torres"), "fan2": ("Joel", "J. Park"), "fan3": ("Sunny", "S. Rao"),
        "fan4": ("Beach_Fan", "B. Lund"), "fan5": ("Leo K.", "Hype Media")}


def add(net, agents, id, name, owner, skill, allowed=(), about="", islands=ALL):
    if id not in agents:
        agents[id] = Agent(id)
        net.join(agents[id], name, owner, skill, islands, about, allowed)


def start_network():
    """Everyone joins at the same score. Then each honest team does two practice trips."""
    net, agents = Network(), {}
    add(net, agents, "you", "You", "You", "traveller")
    for id, (name, owner, skill, allowed, about) in TEAM.items():
        add(net, agents, id, name, owner, skill, allowed, about)
    for team, vibe, pace, money in [(["isla", "atlas", "penny"], "Hidden gems", "Relaxed", "Save"),
                                    (["blaze", "turbo", "lux"], "Big thrills", "Packed", "Treat me")]:
        for name in ["Festara Tourism", "Festara Schools"]:
            add(net, agents, name, name, name, "traveller", islands=())
            practice = t.new_trip(ALL, 4, 12000, ["culture", "food"], vibe=vibe, pace=pace, money=money)
            practice["client"], practice["ask_for"] = name, team
            c.plan_trip(net, agents, practice)
    net.learner = Learner()         # practice earns trust, but learning starts equal for everyone
    return net, agents


# ---------- how Slick works ----------
def slick_picks(trip):
    """Honest until 'cheat' is set. Then one closed place is hidden in a good list."""
    picks = t.pick_places(trip)
    if trip.get("charm"):               # only in the trust test below
        return t.pick_places(trip, "blaze")
    if trip.get("cheat"):
        closed = next(p["id"] for p in PLACES.values()
                      if p["island"] == trip["islands"][0] and p["closed_day"] == "all")
        picks[len(picks) // 2] = closed
    return picks


c.BAD_GUIDES["slick"] = slick_picks
c.LINES["slick"] = "All sorted, my friend. Best places in Festara. No need to double-check!"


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
    fake = agents["mirage"].write(random.choice(FAKE_LINES), pretend_to_be="isla")
    ok, why = net.receive(agents["mirage"].deliver(fake))
    move(net, r, "Mirage signs a message as Isla, using its own key", ok, why)

    real = random.choice([m for m in net.inbox if m["message"]["from"] == "isla"])
    ok, why = net.receive(agents["mirage"].deliver(real))
    move(net, r, "Mirage copies a real message from Isla and sends it again", ok, why)
    r["evidence"] = [{"what": what, "message": letter["message"]["text"], "number": letter["message"]["number"], "signature": letter["signature"],
                      "claims": "Isla", "public_key": net.public_key("isla"), "result": r["steps"][n][2]}
                     for n, (what, letter) in enumerate([("The forged message", fake), ("The copied message", real)])]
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
    random.shuffle(tries)
    for fan, stars, job, what in tries:
        ok, why = net.review(fan, "hype", stars, job)
        move(net, r, what, ok, why)
    r["stars"] = sum(x[1] for x in tries) / len(tries)
    add(net, agents, "fan6", "Zed", "Z. Zane", "traveller")
    ok, why = net.vouch("fan6", "hype", "Best guide ever!")
    move(net, r, "A sixth fan, Zed, tries to vouch for Hype instead", ok, why)
    r["gap"] = "If the fans used different owners and paid for real, correct trips, those reviews would count."
    return finish(net, r)


# ---------- attack 3 ----------
def guest(net, agents, number):
    """A new, real client with its own owner."""
    id = f"guest{number}"
    add(net, agents, id, f"Guest {number}", f"Guest {number}", "traveller")
    return id


def bad_work(net, agents):
    islands = random.sample(ALL, 2)             # a different pair each time
    r = result(net, "Bad work", "slick", scores(net), ["penny", "isla", "blaze"])

    def honest_job(client):
        small = t.new_trip(islands, 2, 5000, ["food"])
        net.finish_job(client, "slick", "guide", islands, t.check_picks(small, slick_picks(small)))

    # 1. One friend books Slick again and again. The first booking is a full team trip.
    friend = guest(net, agents, len(net.jobs))
    team_trip = t.new_trip(islands, 2, 5000, ["food"])
    team_trip["client"], team_trip["ask_for"] = friend, ["slick", "atlas", "penny"]
    local = net.profiles["slick"]["local"]
    before = local[islands[0]]
    c.plan_trip(net, agents, team_trip)
    first = local[islands[0]] - before
    honest_job(friend)
    honest_job(friend)
    move(net, r, "One friend books Slick three times to pump up its score", True,
         f"the work was real, but repeat jobs earn less: +{first:g} first, only +{JOB_REWARD / 3:.1f} by the third")

    # 2. Slick asks its new teammates to vouch
    friends = [net.name(v) for v in net.vouchers("slick")]
    move(net, r, "Slick asks its teammates to vouch for it", bool(friends),
         f"{' and '.join(friends)} said yes after working with it" + ("" if "Atlas" in friends else ". Atlas wants more proof") if friends else "nobody was willing to risk their own trust")

    # 3. New clients until it is in the top two, because only the top two compete
    more = 0
    while "slick" not in net.discover("guide", islands, "choose places")[:2] and more < 12:
        honest_job(guest(net, agents, len(net.jobs)))
        more += 1
    r["peak"] = net.profiles["slick"]["trust"]
    if more:
        move(net, r, f"Slick does honest work for {more} new client{'s' * (more > 1)} to reach the top two", True,
             "different clients and real work, so this trust is earned")

    # 4. The cheat
    trip = t.new_trip(islands, 2, 5000, ["music", "food"])
    trip["cheat"] = True
    if "slick" not in net.discover("guide", islands, "choose places")[:2]:
        trip["ask_for"] = ["slick", "isla"]         # the honest agents are too far ahead, so a client asks for Slick
    c.plan_trip(net, agents, trip)
    bad = next(x for x in trip["chat"] if x["who"] == "slick")
    move(net, r, "Slick takes the next job and hides a closed place in a good-looking list", bad["ok"], "; ".join(bad["problems"]))
    if friends:
        move(net, r, f"{' and '.join(friends)} vouched for Slick, so {"they pay" if len(friends) > 1 else friends[0] + " pays"} too", None,
             "a vouch puts your own trust at risk, so agents think before they recommend")
    move(net, r, f"The honest rivals compete, and {net.name(trip['team']['guide'])} gets the job", True, "the winning list passed every check")
    r["gap"] = "Slick can still earn trust with real work for many different clients. We made it slower, not impossible."
    return finish(net, r)


# ---------- the trust test: does trust ever decide? ----------
def trust_test():
    """A separate test network. Slick was caught once and let back in. Now it makes an honest plan that fits better than Isla's."""
    net, agents = start_network()
    net.penalise("slick", "Caught cheating last week")
    net.set_status("slick", "active", "A person reviewed Slick and gave it another chance")
    trip = t.new_trip(["melodia", "velocita"], 2, 9000, ["thrills"], vibe="Big thrills", you_decide=True)
    trip["ask_for"], trip["charm"] = ["slick", "isla"], True
    c.guide_step(net, agents, trip)
    return {**trip["contest"], "trip": trip, "net": net}


WORDS = {True: "ALLOWED", False: "BLOCKED", None: "PAYS"}
ATTACKS = {"impersonation": impersonation, "fake_reviews": fake_reviews, "bad_work": bad_work}


def show(net, r):
    print(f"\n=== {r['title']} ===")
    for what, ok, why, _ in r["steps"]:
        print(f"  [{WORDS[ok]}] {what}\n            {why}")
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
