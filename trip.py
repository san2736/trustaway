"""Making a trip: how each agent plans, how plain code checks the plan, and how well it fits the traveller."""
from itertools import permutations

from festara import DAYS, FERRY_LEAVES, ISLANDS, PLACES, STAYS, clock, ferry, is_open, rating

GAP = 0.5            # it takes at least half an hour to get between places
SPARE = 0.10         # Penny keeps 10% of the budget for emergencies


# ---------- step 1: the guide picks places ----------
def nights_per_island(trip):
    """Share the days out. Earlier islands get any extra day."""
    each, extra = divmod(trip["days"], len(trip["islands"]))
    return {island: each + (i < extra) for i, island in enumerate(trip["islands"])}


def pick_places(trip, style="isla"):
    """Isla likes hidden gems and evenings, and is nervous about thrills. Blaze likes thrills and famous (pricey) places. Both use your interests."""
    def points(p):
        score = 3 * (p["interest"] in trip["interests"]) + rating(p["id"])
        if style == "blaze":
            return score + 4 * (p["interest"] == "thrills") + p["price"] / 300
        return score + 4 * p["gem"] + (p["opens"] >= 17) - 3 * (p["interest"] == "thrills")

    picks = []
    for island, days in nights_per_island(trip).items():
        options = [p for p in PLACES.values() if p["island"] == island and p["closed_day"] != "all"]
        picks += [p["id"] for p in sorted(options, key=points, reverse=True)[:min(8, 4 * days)]]
    return picks


def check_picks(trip, picks):
    problems = []
    for id in picks:
        place = PLACES.get(id)
        if not place:
            problems.append(f"'{id}' does not exist")
        elif place["island"] not in trip["islands"]:
            problems.append(f"{place['name']} is not on your islands")
        elif place["closed_day"] == "all":
            problems.append(f"{place['name']} is shut for repairs")
    return problems


# ---------- step 2: the planner builds the days ----------
def best_order(trip):
    """Try every island order and keep the one with the least time at sea."""
    def sea_time(order):
        boats = [ferry(a, b, trip["cancelled"]) for a, b in zip(order, order[1:])]
        return sum(b["hours"] for b in boats), sum(b["price"] for b in boats)
    return min(permutations(trip["islands"]), key=sea_time)


def build_route(trip, picks, style="atlas"):
    """Atlas plans 3 stops a day with an hour between them. Turbo plans up to 5 with half an hour."""
    gap, most = (GAP, 5) if style == "turbo" else (1, 3)
    nights = nights_per_island(trip)
    left, days, previous = list(picks), [], None
    for island in best_order(trip):
        for n in range(nights[island]):
            day = {"day": DAYS[(DAYS.index(trip["start"]) + len(days)) % 7], "island": island,
                   "boat": None, "stops": []}
            now = 9
            if n == 0 and previous:
                day["boat"] = ferry(previous, island, trip["cancelled"])
                now = FERRY_LEAVES + day["boat"]["hours"] + gap
            while len(day["stops"]) < most:
                options = []
                for id in left:
                    p = PLACES[id]
                    start = max(now, p["opens"])
                    if p["island"] == island and is_open(p, day["day"]) and start + p["hours"] <= p["closes"]:
                        options.append((start, p["closes"], id))
                if not options:
                    break
                start, _, id = min(options)          # the place we can start soonest
                day["stops"].append({"place": id, "start": start, "end": start + PLACES[id]["hours"]})
                now = start + PLACES[id]["hours"] + gap
                left.remove(id)
            days.append(day)
        previous = island
    return days


def route_with_favourite(trip, picks, style):
    """If you voted to keep a place and it did not fit, make room by leaving out other places on that island."""
    days, keep = build_route(trip, picks, style), trip["keep"]
    while keep and keep not in [s["place"] for d in days for s in d["stops"]]:
        others = [s["place"] for d in days if d["island"] == PLACES[keep]["island"] for s in d["stops"]]
        if not others:
            return build_route(trip, trip["picks"], style)      # it is shut on every day we are there
        picks = [p for p in picks if p != others[-1]]
        days = build_route(trip, picks, style)
    return days


def check_route(trip, days):
    problems = []
    if len(days) != trip["days"]:
        problems.append("wrong number of days")
    if {d["island"] for d in days} != set(trip["islands"]):
        problems.append("an island is missing")
    previous = None
    for i, d in enumerate(days):
        if d["day"] != DAYS[(DAYS.index(trip["start"]) + i) % 7]:
            problems.append(f"day {i + 1} has the wrong weekday")
        free_from = 0
        if previous and previous != d["island"]:
            real_boat = ferry(previous, d["island"], trip["cancelled"])
            if d["boat"] != real_boat:
                problems.append(f"the boat to {ISLANDS[d['island']]['name']} is not running")
            free_from = FERRY_LEAVES + real_boat["hours"] + GAP
        for s in d["stops"]:
            p = PLACES[s["place"]]
            if p["island"] != d["island"]:
                problems.append(f"{p['name']} is on another island")
            if not is_open(p, d["day"]):
                problems.append(f"{p['name']} is closed on {d['day']}")
            if s["start"] < p["opens"] or s["end"] > p["closes"] or s["end"] - s["start"] < p["hours"]:
                problems.append(f"{p['name']} does not fit its opening hours")
            if s["start"] < free_from:
                problems.append(f"no time to reach {p['name']} by {clock(s['start'])}")
            free_from = s["end"] + GAP
        previous = d["island"]
    return problems


# ---------- step 3: the budget agent picks stays and adds up the cost ----------
def add_up(days, stays):
    cost = {"stays": sum(STAYS[d["island"]][stays[d["island"]]] for d in days),
            "boats": sum(d["boat"]["price"] for d in days if d["boat"]),
            "places": sum(PLACES[s["place"]]["price"] for d in days for s in d["stops"])}
    cost["total"] = sum(cost.values())
    return cost


def smallest_budget(trip):
    """Cheapest beds and boats, with 10% spare. Below this, no honest plan exists."""
    empty_days = build_route(trip, [])
    cheapest = {i: min(STAYS[i], key=STAYS[i].get) for i in trip["islands"]}
    return int(add_up(empty_days, cheapest)["total"] / (1 - SPARE)) + 1


def fit_budget(trip, days, keep=None, style="penny"):
    """Penny starts with the cheapest beds and keeps 10% spare. Lux starts nicer and keeps only 3%."""
    limit = trip["budget"] * (1 - (0.03 if style == "lux" else SPARE))
    days = [{**d, "stops": list(d["stops"])} for d in days]
    beds = {i: sorted(STAYS[i], key=STAYS[i].get) for i in trip["islands"]}      # cheapest first
    stays = {i: beds[i][0] for i in beds}
    if style == "lux":
        nicer = {i: beds[i][1] for i in beds}
        if add_up([{**d, "stops": []} for d in days], nicer)["total"] <= 0.7 * limit:
            stays = nicer
    dropped = []
    while add_up(days, stays)["total"] > limit:
        stops = [(PLACES[s["place"]]["price"], s["place"] != keep, d, s) for d in days for s in d["stops"]]
        stops = [x for x in stops if x[0] > 0]
        if not stops:
            break
        _, _, day, stop = max(stops, key=lambda x: (x[1], x[0]))   # the place you voted for goes last
        day["stops"].remove(stop)
        dropped.append(PLACES[stop["place"]]["name"])
    upgrades = []
    for island in stays:
        for stay in reversed(beds[island]):
            better = STAYS[island][stay] > STAYS[island][stays[island]]
            if better and (style == "lux" or not upgrades) and add_up(days, {**stays, island: stay})["total"] <= limit:
                stays[island] = stay
                upgrades.append(stay)
    return {"days": days, "stays": stays, "cost": add_up(days, stays), "dropped": dropped, "upgrades": upgrades}


def check_budget(trip, plan):
    problems = check_route(trip, plan["days"])
    if plan["cost"] != add_up(plan["days"], plan["stays"]):
        problems.append("the total is added up wrong")
    if plan["cost"]["total"] > trip["budget"]:
        problems.append("it goes over your budget")
    return problems


# ---------- how well does a plan fit this traveller? (0 to 100) ----------
def guide_fit(trip, picks):
    """50 points for your interests, 30 for the kind of trip you want, 20 for good reviews."""
    here = [p for p in PLACES.values() if p["island"] in trip["islands"] and p["closed_day"] != "all"]
    special = [p["id"] for p in here if (p["interest"] == "thrills" if trip["vibe"] == "Big thrills" else p["gem"])]
    matches = [PLACES[p]["interest"] in trip["interests"] or not trip["interests"] for p in picks]
    stars = sum(rating(p) for p in picks) / len(picks)
    return round(50 * sum(matches) / len(picks) + 30 * len(set(special) & set(picks)) / len(special) + 20 * (stars - 3) / 2)


def stops_per_day(days):
    return sum(len(d["stops"]) for d in days) / len(days)


def planner_fit(trip, days):
    """Relaxed travellers want about 2.5 stops a day. Busy ones want about 4."""
    wanted = 4 if trip["pace"] == "Packed" else 2.5
    return round(max(0, 100 - 40 * abs(stops_per_day(days) - wanted)))


def comfort(plan):
    """1 is the cheapest bed on each island, 3 is the best."""
    beds = {i: sorted(STAYS[i], key=STAYS[i].get) for i in plan["stays"]}
    return sum(beds[i].index(stay) + 1 for i, stay in plan["stays"].items()) / len(beds)


def budget_fit(trip, plan):
    """Savers want money left over. Treat-me travellers want better beds."""
    if trip["money"] == "Treat me":
        return round(100 * comfort(plan) / 3)
    return round(min(100, 400 * (1 - plan["cost"]["total"] / trip["budget"])))


def new_trip(islands, days, budget, interests, start="Fri", use_ai=False, vibe="Hidden gems", pace="Relaxed",
             money="Save", you_decide=False):
    return {"islands": list(islands), "days": days, "budget": budget, "interests": list(interests), "start": start,
            "vibe": vibe, "pace": pace, "money": money, "you_decide": you_decide, "use_ai": use_ai, "client": "you",
            "ask_for": [],          # agents this client asked for by name
            "cancelled": [], "keep": None, "team": {}, "job_ids": {}, "counted": False,
            "contest": None,        # the contest being decided now
            "history": [], "chat": [], "posts": []}
