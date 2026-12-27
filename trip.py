"""Making a trip: how each agent plans, how plain code checks the plan, and how well it fits the traveller."""
from copy import deepcopy
from itertools import permutations
from math import ceil

from festara import CROWDED, DAYS, FERRY_LEAVES, ISLANDS, PLACES, STAYS, clock, ferry, is_open, rating

GAP = 0.5            # it takes at least half an hour to get between places
LATEST = {"Relaxed": 22}      # a relaxed day ends by 10 PM. Other days may run until midnight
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

    each = 4 if trip["pace"] == "Packed" else 3         # leaves some places out, so the two guides can differ
    picks = []
    for island, days in nights_per_island(trip).items():
        options = [p for p in PLACES.values() if p["island"] == island and p["closed_day"] != "all"]
        picks += [p["id"] for p in sorted(options, key=points, reverse=True)[:min(8, max(4, each * days))]]
    return picks


def check_picks(trip, picks):
    problems = [f"nothing was picked on {ISLANDS[i]['name']}" for i in trip["islands"]
                if not any(PLACES.get(id, {}).get("island") == i for id in picks)]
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
def best_orders(trip):
    """Try every island order. The one with the least time at sea comes first."""
    def sea_time(order):
        boats = [ferry(a, b, trip["cancelled"]) for a, b in zip(order, order[1:])]
        return sum(b["hours"] for b in boats), sum(b["price"] for b in boats)
    return sorted(permutations(trip["islands"]), key=sea_time)


def build_route(trip, picks, style="atlas", fewer=0, order=0):
    """Atlas plans 3 stops a day with an hour between them. Turbo plans up to 5 with half an hour."""
    gap, most = (GAP, 5) if style == "turbo" else (1, 3)
    most = max(1, most - fewer)
    orders = best_orders(trip)
    latest = LATEST.get(trip["pace"], 24)
    nights = nights_per_island(trip)
    left, days, previous = list(picks), [], None
    for island in orders[min(order, len(orders) - 1)]:
        for n in range(nights[island]):
            day = {"day": DAYS[(DAYS.index(trip["start"]) + len(days)) % 7], "island": island,
                   "boat": None, "stops": []}
            now = 9
            if n == 0 and previous:
                day["boat"] = ferry(previous, island, trip["cancelled"])
                now = FERRY_LEAVES + day["boat"]["hours"] + gap
            here = sum(PLACES[id]["island"] == island for id in left)
            fair = ceil(here / (nights[island] - n))            # save some places for the other days here
            while len(day["stops"]) < min(most, fair):
                options = []
                for id in left:
                    p = PLACES[id]
                    start = max(now, p["opens"])
                    if p["island"] == island and is_open(p, day["day"]) and start + p["hours"] <= min(p["closes"], latest):
                        options.append((start, p["closes"], id))
                if not options:
                    break
                start, _, id = min(options)          # the place we can start soonest
                day["stops"].append({"place": id, "start": start, "end": start + PLACES[id]["hours"]})
                now = start + PLACES[id]["hours"] + gap
                left.remove(id)
            days.append(day)
        previous = island
    fill_empty_days(days, latest)
    return days


def fill_empty_days(days, latest):
    """If a day has nothing, move one stop there from a fuller day on the same island."""
    for empty in [d for d in days if not d["stops"]]:
        for full in [d for d in days if d["island"] == empty["island"] and len(d["stops"]) > 1]:
            for stop in full["stops"]:
                p = PLACES[stop["place"]]
                start = max(FERRY_LEAVES + empty["boat"]["hours"] + 1 if empty["boat"] else 9, p["opens"])
                if not empty["stops"] and is_open(p, empty["day"]) and start + p["hours"] <= min(p["closes"], latest):
                    empty["stops"] = [{"place": p["id"], "start": start, "end": start + p["hours"]}]
                    full["stops"] = [s for s in full["stops"] if s is not stop]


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
            if s["end"] > LATEST.get(trip["pace"], 24):
                problems.append(f"{p['name']} ends too late for a relaxed day")
        previous = d["island"]
    return problems


def check_no_empty_day(trip, days):
    """An empty day is the planner's fault only if a stop from a fuller day could have filled it."""
    fixed = deepcopy(days)
    fill_empty_days(fixed, LATEST.get(trip["pace"], 24))
    return [f"{old['day']} is empty" for old, new in zip(days, fixed) if new["stops"] and not old["stops"]]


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


def fit_budget(trip, days, style="penny", upgrade=True, simple_start=False, last_first=False):
    """Penny starts with the cheapest beds and keeps 10% spare. Lux starts nicer and keeps only 3%."""
    limit = trip["budget"] * (1 - (0.03 if style == "lux" else SPARE))
    days = [{**d, "stops": list(d["stops"])} for d in days]
    beds = {i: sorted(STAYS[i], key=STAYS[i].get) for i in trip["islands"]}      # cheapest first
    stays = {i: beds[i][0] for i in beds}
    if style == "lux" and not simple_start:
        nicer = {i: beds[i][1] for i in beds}
        if add_up([{**d, "stops": []} for d in days], nicer)["total"] <= 0.7 * limit:
            stays = nicer
    dropped = []
    while add_up(days, stays)["total"] > limit:
        stops = [(PLACES[s["place"]]["price"], d, s) for d in days for s in d["stops"] if PLACES[s["place"]]["price"]]
        if not stops:
            break
        _, day, stop = max(stops, key=lambda x: (len(x[1]["stops"]) > 1, x[0]))     # empty a day only as a last resort
        day["stops"].remove(stop)
        dropped.append(PLACES[stop["place"]]["name"])
    upgrades = []
    for island in (reversed(list(stays)) if last_first else list(stays)) if upgrade else []:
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


# ---------- the choices: up to three different plans that all pass the checks ----------
def route_options(trip, picks, style):
    """The usual plan, one with a stop fewer each day, and one with another island order."""
    plans = [build_route(trip, picks, style), build_route(trip, picks, style, fewer=1), build_route(trip, picks, style, order=1)]
    return different([p for p in plans if not check_route(trip, p) + check_no_empty_day(trip, p)]) or plans[:1]


def budget_options(trip, days, style):
    """The usual plan, one that spends less on beds, and one that upgrades another island first."""
    second = fit_budget(trip, days, style, simple_start=True) if style == "lux" else fit_budget(trip, days, style, upgrade=False)
    plans = [fit_budget(trip, days, style), second, fit_budget(trip, days, style, last_first=True)]
    return different([p for p in plans if not check_budget(trip, p)]) or plans[:1]


def different(plans):
    return [p for i, p in enumerate(plans) if p not in plans[:i]]


# ---------- how well does a plan fit this traveller? (0 to 100) ----------
# vibe, pace and money can be None: the traveller has no preference, so neither rival gets a head start.
def guide_fit(trip, picks):
    """50 points for your interests, 30 for the kind of trip you want, 20 for good reviews."""
    here = [p for p in PLACES.values() if p["island"] in trip["islands"] and p["closed_day"] != "all"]
    thrills = [p["id"] for p in here if p["interest"] == "thrills"]
    special = thrills if trip["vibe"] == "Big thrills" else [p["id"] for p in here if p["gem"]]
    matches = [PLACES[p]["interest"] in trip["interests"] or not trip["interests"] for p in picks]
    stars = sum(rating(p) for p in picks) / len(picks)
    liked, reviews = sum(matches) / len(picks), (stars - 3) / 2
    if not trip["vibe"]:                # no preference, so those 30 points move to interests and reviews
        return round(70 * liked + 30 * reviews)
    vibe = len(set(special) & set(picks)) / len(special)
    if trip["vibe"] == "Hidden gems":   # quiet trips also lose points for loud, busy places
        vibe -= 0.5 * len(set(thrills) & set(picks)) / len(thrills)
    return round(50 * liked + 30 * max(0, vibe) + 20 * reviews)


def crowded_stops(days):
    """Every stop that starts in its island's busy hours."""
    return [(day, stop) for day in days for stop in day["stops"] if CROWDED[day["island"]][0] <= stop["start"] < CROWDED[day["island"]][1]]


def stops_per_day(days):
    return sum(len(d["stops"]) for d in days) / len(days)


def planner_fit(trip, days):
    """Relaxed travellers want about 2.5 stops a day. Busy ones want about 4."""
    wanted = {"Packed": 4, "Relaxed": 2.5}.get(trip["pace"], 3.2)
    return round(max(0, 100 - 40 * abs(stops_per_day(days) - wanted)))


def comfort(plan):
    """1 is the cheapest bed on each island, 3 is the best."""
    beds = {i: sorted(STAYS[i], key=STAYS[i].get) for i in plan["stays"]}
    return sum(beds[i].index(stay) + 1 for i, stay in plan["stays"].items()) / len(beds)


def budget_fit(trip, plan):
    """Savers want money left over. Treat-me travellers want better beds."""
    treat = 100 * comfort(plan) / 3
    save = min(100, 400 * (1 - plan["cost"]["total"] / trip["budget"]))
    return round({"Treat me": treat, "Save": save}.get(trip["money"], (treat + save) / 2))


def new_trip(islands, days, budget, interests, start="Fri", use_ai=False, vibe=None, pace=None,
             money=None, you_decide=False):
    return {"islands": list(islands), "days": days, "budget": budget, "interests": list(interests), "start": start,
            "vibe": vibe, "pace": pace, "money": money, "you_decide": you_decide, "show_battle": use_ai or you_decide, "use_ai": use_ai, "client": "you",
            "ask_for": [],          # agents this client asked for by name
            "cancelled": [], "team": {}, "job_ids": {}, "owed": set(), "talked": False, "settled": False, "friends": False,
            "changes": [], "old_plan": None,
            "contest": None,        # the contest being decided now
            "vote": None,           # the team vote on the priciest place
            "history": [], "chat": []}


def fit_reason(trip, skill, work):
    """The facts behind a Fit score, in plain words."""
    if skill == "guide":
        here = [p for p in PLACES.values() if p["island"] in trip["islands"] and p["closed_day"] != "all"]
        liked = sum(PLACES[p]["interest"] in trip["interests"] for p in work)
        parts = [f"{liked} of {len(work)} places match your interests"] if trip["interests"] else []
        kind = {"Big thrills": ("thrill places", lambda p: p["interest"] == "thrills"), "Hidden gems": ("hidden gems", lambda p: p["gem"])}.get(trip["vibe"])
        if kind:
            special = [p["id"] for p in here if kind[1](p)]
            parts.append(f"{len(set(special) & set(work))} of {len(special)} {kind[0]}")
        return ", ".join(parts + [f"reviews average {sum(rating(p) for p in work) / len(work):.1f} stars"])
    if skill == "planner":
        wanted = {"Packed": "about 4", "Relaxed": "about 2.5"}.get(trip["pace"], "about 3.2, as you had no preference")
        return f"{stops_per_day(work):.1f} stops a day, and the aim was {wanted}"
    left = 100 * (1 - work["cost"]["total"] / trip["budget"])
    return f"{left:.0f}% of the budget is left, and the beds score {comfort(work):.1f} out of 3 for comfort"
