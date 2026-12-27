"""Planning a trip: three agents do the work, and plain code checks each result."""
from itertools import permutations

import ai
from festara import DAYS, FERRY_LEAVES, ISLANDS, PLACES, STAYS, clock, ferry, is_open, rating

GAP = 0.5            # half an hour to get between places
STOPS_PER_DAY = 3
SPARE = 0.10         # Penny keeps 10% of the budget for emergencies

PERSONAS = {
    "isla": "Isla, a warm, nostalgic and slightly dramatic local guide who loves evenings",
    "penny": "Penny, a witty, competitive bargain hunter who is secretly generous",
    "atlas": "Atlas, a calm, dry-humoured route planner who worries about ferries",
}


# ---------- step 1: the guide picks places ----------
def nights_per_island(trip):
    """Share the days out. Earlier islands get any extra day."""
    each, extra = divmod(trip["days"], len(trip["islands"]))
    return {island: each + (i < extra) for i, island in enumerate(trip["islands"])}


def pick_places(trip):
    """Hidden gem first, then your interests, good reviews and evening places."""
    picks = []
    for island, days in nights_per_island(trip).items():
        options = [p for p in PLACES.values() if p["island"] == island and p["closed_day"] != "all"]
        options.sort(key=lambda p: -(5 * p["gem"] + 3 * (p["interest"] in trip["interests"]) + rating(p["id"]) + (p["opens"] >= 17)))
        picks += [p["id"] for p in options[:3 * days]]
    return picks


def pick_with_ai(trip):
    """Gemini may choose the places, but only from the real list. Otherwise use pick_places."""
    backup = pick_places(trip)
    allowed = {p["id"]: [p["name"], p["island"], p["interest"], p["price"], rating(p["id"])] for p in PLACES.values()
               if p["island"] in trip["islands"] and p["closed_day"] != "all"}
    answer = ai.ask(f"You are {PERSONAS['isla']}. Choose {len(backup)} places, spread over every island, for a "
                    f"traveller who likes {trip['interests']}. Places (name, island, type, price, stars): {allowed}. Reply as JSON: "
                    '{"picks": ["id", ...]}')
    chosen = answer.get("picks") if answer else None
    chosen = [id for id in chosen if id in allowed] if isinstance(chosen, list) else []
    return list(dict.fromkeys(chosen + backup))[:len(backup)]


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


def build_route(trip, picks):
    nights = nights_per_island(trip)
    left, days, previous = list(picks), [], None
    for island in best_order(trip):
        for n in range(nights[island]):
            day = {"day": DAYS[(DAYS.index(trip["start"]) + len(days)) % 7], "island": island,
                   "boat": None, "stops": []}
            now = 9
            if n == 0 and previous:
                day["boat"] = ferry(previous, island, trip["cancelled"])
                now = FERRY_LEAVES + day["boat"]["hours"] + GAP
            while len(day["stops"]) < STOPS_PER_DAY:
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
                now = start + PLACES[id]["hours"] + GAP
                left.remove(id)
            days.append(day)
        previous = island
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


def fit_budget(trip, days, keep=None):
    """Drop the priciest stops until it fits, then upgrade one stay if money is left."""
    limit = trip["budget"] * (1 - SPARE)
    days = [{**d, "stops": list(d["stops"])} for d in days]
    stays = {i: min(STAYS[i], key=STAYS[i].get) for i in trip["islands"]}
    dropped = []
    while add_up(days, stays)["total"] > limit:
        stops = [(PLACES[s["place"]]["price"], s["place"] != keep, d, s) for d in days for s in d["stops"]]
        stops = [x for x in stops if x[0] > 0]
        if not stops:
            break
        _, _, day, stop = max(stops, key=lambda x: (x[1], x[0]))   # the place you voted for goes last
        day["stops"].remove(stop)
        dropped.append(PLACES[stop["place"]]["name"])
    treat = None
    for island in stays:
        for stay in sorted(STAYS[island], key=STAYS[island].get, reverse=True):
            if not treat and stay != stays[island] and add_up(days, {**stays, island: stay})["total"] <= limit:
                stays[island] = treat = stay
    return {"days": days, "stays": stays, "cost": add_up(days, stays), "dropped": dropped, "treat": treat}


def check_budget(trip, plan):
    problems = check_route(trip, plan["days"])
    if plan["cost"] != add_up(plan["days"], plan["stays"]):
        problems.append("the total is added up wrong")
    if plan["cost"]["total"] > trip["budget"]:
        problems.append("it goes over your budget")
    return problems


# ---------- putting the team together ----------
def hire(net, agents, trip, skill, permission, finder, do_work, check, client="you"):
    """Find the best agent, get signed work, check it. If it fails, try the next agent."""
    for id in net.discover(skill, trip["islands"], permission):
        score = net.match_score(id, trip["islands"])
        net.note(finder, f"Chose {net.name(id)} for the {skill} job", f"Best match for these islands: {score:g} points")
        work, line = do_work(id)
        accepted, _ = net.receive(agents[id].write(line, work), sent_by=id)
        if not accepted:
            continue
        problems = check(work)
        job = net.finish_job(client, id, skill, trip["islands"], problems)
        trip["chat"].append({"who": id, "text": line, "ok": not problems, "problems": problems})
        if not problems:
            trip["team"][skill], trip["job_ids"][skill] = id, job["id"]
            return work
    raise RuntimeError(f"No {skill} is available. They may be stopped or suspended.")


def speak(trip, id, facts, backup):
    return ai.say(PERSONAS[id], facts, backup) if trip["use_ai"] else backup


def new_trip(islands, days, budget, interests, start="Fri", use_ai=False):
    return {"islands": list(islands), "days": days, "budget": budget, "interests": list(interests), "start": start,
            "cancelled": [], "chat": [], "team": {}, "job_ids": {}, "keep": None,
            "use_ai": use_ai}


def guide_step(net, agents, trip):
    def work(id):
        if id in BAD_GUIDES:
            picks = BAD_GUIDES[id](trip)
        else:
            picks = pick_with_ai(trip) if trip["use_ai"] else pick_places(trip)
        gems = [PLACES[p]["name"] for p in picks if p in PLACES and PLACES[p]["gem"]]
        facts = f"I picked {len(picks)} places, and you must not miss {gems[0] if gems else 'the evenings'}."
        line = LINES.get(id) or speak(trip, "isla", facts, "Oh, you'll never forget this. " + facts)
        return picks, line
    trip["picks"] = hire(net, agents, trip, "guide", "choose places", "you", work, lambda w: check_picks(trip, w))
    trip["argument"] = max(trip["picks"], key=lambda id: PLACES[id]["price"])   # the priciest place
    trip["fight"] = fight_lines(trip, trip["team"]["guide"])


def fight_lines(trip, guide):
    """The guide and Penny take turns: guide, Penny, guide, Penny."""
    place = PLACES[trip["argument"]]
    share = round(100 * place["price"] / trip["budget"])
    island = ISLANDS[place["island"]]["name"]
    backup = [f"{place['name']} is the heart of {island}. We cannot skip it!",
              f"It costs {place['price']:,} shells. That is {share}% of the whole budget!",
              "In ten years you will remember that evening, not the price.",
              "In ten years I will still remember the price."]
    if not trip["use_ai"] or guide != "isla":
        return backup
    answer = ai.ask(f"Write a funny, friendly argument for a travel app. A is {PERSONAS['isla']} and wants to keep "
                    f"{place['name']} on {island}. B is {PERSONAS['penny']} and wants to skip it. It costs "
                    f"{place['price']} shells, {share}% of the budget. Add no other facts. Four lines in the order "
                    'A, B, A, B, each under 18 words. Reply as JSON: {"lines": ["", "", "", ""]}')
    lines = answer.get("lines") if answer else None
    good = isinstance(lines, list) and len(lines) == 4 and all(isinstance(x, str) and x for x in lines)
    return lines if good else backup


def vote_step(net, trip, keep):
    """You settle the argument between the guide and Penny over the priciest place."""
    place, name = trip["argument"], PLACES[trip["argument"]]["name"]
    if keep:
        trip["keep"] = place
    else:
        trip["picks"] = [p for p in trip["picks"] if p != place]
    trip["kept"] = keep
    net.note("You", f"Voted to {'keep' if keep else 'skip'} {name}", "Traveller vote", "human")


def route_step(net, agents, trip):
    def work(id):
        days = build_route(trip, trip["picks"])
        order = " then ".join(dict.fromkeys(ISLANDS[d["island"]]["name"] for d in days))
        missed = len(trip["picks"]) - sum(len(d["stops"]) for d in days)
        facts = f"The order is {order}, with half an hour between stops."
        if missed:
            facts += f" I could not fit {missed} of the places."
        return days, speak(trip, "atlas", facts, facts + " Nobody runs for a ferry on my watch.")
    trip["route"] = hire(net, agents, trip, "planner", "plan routes", trip["team"]["guide"], work,
                         lambda w: check_route(trip, w))


def budget_step(net, agents, trip):
    def work(id):
        plan = fit_budget(trip, trip["route"], trip["keep"])
        facts = f"It comes to {plan['cost']['total']:,} shells out of {trip['budget']:,}."
        if plan["dropped"]:
            facts += f" I cut {', '.join(plan['dropped'])}."
        if plan["treat"]:
            facts += f" I saved enough for one treat: {plan['treat']}."
        return plan, speak(trip, "penny", facts, facts + " You're welcome.")
    trip["plan"] = hire(net, agents, trip, "budget", "spend budget", trip["team"]["planner"], work,
                        lambda w: check_budget(trip, w))


def cancel_ferry(net, trip):
    """Surprise: the first fast ferry in the plan is cancelled."""
    order = list(dict.fromkeys(d["island"] for d in trip["route"]))
    pair = tuple(sorted(order[:2]))
    trip["cancelled"].append(pair)
    names = " and ".join(ISLANDS[i]["name"] for i in pair)
    net.note("Festara Ferries", f"Ferry between {names} cancelled", "Storm warning", "bad")
    trip["chat"].append({"who": "storm", "text": f"the ferry between {names} is cancelled. The team must plan again."})


def plan_trip(net, agents, trip, keep=False):
    """Run every step in one go. The app runs the same steps one at a time."""
    guide_step(net, agents, trip)
    vote_step(net, trip, keep)
    route_step(net, agents, trip)
    budget_step(net, agents, trip)
    return trip


# Bad agents add their own way of working here (see attacks.py).
BAD_GUIDES, LINES = {}, {}
