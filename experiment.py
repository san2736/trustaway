"""Does trust help? A simulation with real Network code.  Run:  python experiment.py

20 guides compete for 200 trips. 6 of them (30%) cheat on half of their jobs.
Honest guides also slip up on 3% of jobs. We compare four ways to choose a guide.
"""
import json
import random
from statistics import mean, stdev

from contest import LEARNED_PART, TRUST_PART
from festara import ISLANDS
from network import Agent, Network

GUIDES, CHEATS, TRIPS, REPEATS = 20, 6, 200, 40


def run(method, seed):
    """Returns a list with True for each trip where the first guide chosen did bad work."""
    dice = random.Random(seed)
    net, bad_trips = Network(), []
    guides = [f"g{i}" for i in range(GUIDES)]
    dice.shuffle(guides)
    cheats = set(dice.sample(guides, CHEATS))
    for id in guides:
        net.join(Agent(id), id, id, "guide", ISLANDS, "", ["choose places"])
    for i in range(50):
        net.join(Agent(f"c{i}"), f"c{i}", f"c{i}", "traveller")
    # Ordinary star ratings, kept fair: everyone starts with five reviews. Honest guides earned theirs.
    # Cheats faked theirs, and post five more fakes after each bad job, because fakes are free there.
    stars = {id: [5] * 5 if id in cheats else [1 if dice.random() < 0.03 else 5 for _ in range(5)] for id in guides}

    for _ in range(TRIPS):
        islands = dice.sample(list(ISLANDS), 2)
        if method == "Trust only":
            guide = net.discover("guide", islands, "choose places")[0]
        elif method == "Trustaway":     # trust plus learning, as in the app (every plan fits equally well here)
            guide = max(net.discover("guide", islands, "choose places")[:2],
                        key=lambda id: TRUST_PART * net.match_score(id, islands) / 100 + LEARNED_PART * net.learner.score(id, guides))
        elif method == "Star ratings":
            guide = max(guides, key=lambda id: (mean(stars[id]), dice.random()))
        else:
            guide = dice.choice(guides)
        bad = dice.random() < (0.5 if guide in cheats else 0.03)
        net.finish_job(f"c{dice.randrange(50)}", guide, "guide", islands, ["bad work"] if bad else [])
        net.learner.add(guide, 0 if bad else 1)
        stars[guide] += [1] + [5] * 5 * (guide in cheats) if bad else [5]
        bad_trips.append(bad)
    return bad_trips


def main():
    results = {}
    for method in ["Random choice", "Star ratings", "Trust only", "Trustaway"]:
        runs = [run(method, seed) for seed in range(REPEATS)]
        rates = [100 * mean(r) for r in runs]
        results[method] = {"bad_per_100": round(mean(rates), 1), "spread": round(stdev(rates), 1),
                           "first_50": round(100 * mean(mean(r[:50]) for r in runs), 1),
                           "last_50": round(100 * mean(mean(r[-50:]) for r in runs), 1)}
        print(method, results[method])
    with open("results.json", "w") as file:
        json.dump(results, file, indent=2)


if __name__ == "__main__":
    main()
