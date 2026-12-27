"""Rival agents compete for each job. This file runs the contest, hires the winner and lets the network learn."""
import ai
from festara import ISLANDS, PLACES, rating
from network import VOUCH_NEEDS
from trip import (budget_fit, check_budget, check_picks, check_route, comfort, fit_budget, guide_fit,
                  pick_places, planner_fit, route_with_favourite, stops_per_day)

PERSONAS = {
    "isla": "Isla, a warm, nostalgic and slightly dramatic local guide who loves hidden gems and evenings",
    "blaze": "Blaze, a loud, fiery guide who loves thrills and famous places",
    "atlas": "Atlas, a calm, dry-humoured route planner who worries about ferries and leaves an hour between stops",
    "turbo": "Turbo, a restless route planner who never sits still and packs in as many stops as possible",
    "penny": "Penny, a witty, competitive bargain hunter who is secretly generous",
    "lux": "Lux, an elegant budget agent who thinks a good view is worth paying for",
}
JOB_TITLES = {"guide": "local guide", "planner": "route planner", "budget": "budget agent"}
RESULT = {"guide": "picks", "planner": "route", "budget": "plan"}      # where the winning work is kept on the trip
TRUST_PART, FIT_PART, LEARNED_PART = 40, 40, 20                         # the three parts of a contest score

BAD_GUIDES, LINES = {}, {}      # attacks.py adds Slick's way of working here


# ---------- the contest ----------
def contest(net, agents, trip, skill, permission, finder, do_work, check, fit):
    """The two best-ranked agents each make a real plan. Bad plans are thrown out, and the next agent steps in."""
    found = net.discover(skill, trip["islands"], permission)
    found = [id for id in found if id in trip["ask_for"]] or found      # the client asked for an agent by name
    where = ", ".join(ISLANDS[i]["name"] for i in trip["islands"])
    post = net.post(finder, f"Looking for a {JOB_TITLES[skill]} for {where}.", "job")
    trip["posts"].append(post)

    entries = []
    for id in found:
        if len(entries) == 2:
            break
        work, line = do_work(id)
        accepted, _ = net.receive(agents[id].write(line, work), sent_by=id)
        if not accepted:
            continue
        problems = check(work)
        if problems:
            net.finish_job(trip["client"], id, skill, trip["islands"], problems)
            trip["chat"].append({"who": id, "text": line, "ok": False, "problems": problems})
            post["replies"].append((finder, f"{net.name(id)}, your plan is rejected: {'; '.join(problems)}."))
            continue
        vouched = [net.name(v) for v in net.vouchers(id)]
        post["replies"].append((id, line + (f" {' and '.join(vouched)} vouched for me." if vouched else "")))
        entries.append({"id": id, "work": work, "line": line, "fit": fit(work),
                        "trust": net.match_score(id, trip["islands"])})
    if not entries:
        raise RuntimeError(f"No {JOB_TITLES[skill]} is available. They may be stopped or suspended.")

    for e in entries:
        e["parts"] = {"Trust": TRUST_PART * min(100, e["trust"]) / 100, "Fit": FIT_PART * e["fit"] / 100,
                      "Learned": LEARNED_PART * net.learner.score(e["id"], found)}
        e["total"] = round(sum(e["parts"].values()), 1)
    entries.sort(key=lambda e: -e["total"])
    trip["contest"] = {"skill": skill, "finder": finder, "entries": entries, "post": post, "winner": None}
    net.note(finder, f"Recommends {net.name(entries[0]['id'])} as {JOB_TITLES[skill]}",
             " against ".join(f"{net.name(e['id'])} {e['total']:g}" for e in entries))
    if not trip["you_decide"] or len(entries) == 1:
        choose(net, trip, entries[0]["id"], by_you=False)


def choose(net, trip, id, by_you=True):
    """Hire the winner. Then the network learns from the choice."""
    c = trip["contest"]
    skill, winner = c["skill"], next(e for e in c["entries"] if e["id"] == id)
    if net.profiles[id]["status"] != "active":
        raise RuntimeError(f"{net.name(id)} is {net.profiles[id]['status']} and cannot be hired.")
    job = net.finish_job(trip["client"], id, skill, trip["islands"], [])
    if by_you:
        for e in c["entries"]:
            net.learner.add(e["id"], 1 if e["id"] == id else 0)     # your pick is a win, the other a loss
        net.note("You", f"Hired {net.name(id)}", f"You compared both plans. The network recommended {net.name(c['entries'][0]['id'])}", "human")
    else:
        net.learner.add(id, winner["fit"] / 100)
        net.note(c["finder"], f"Hired {net.name(id)}", f"Highest score: {winner['total']:g}")
    c["post"]["replies"].append((c["finder"], f"{net.name(id)}, you're hired."))
    c["winner"] = id
    trip["history"].append(c)
    trip["contest"] = None
    trip[RESULT[skill]], trip["team"][skill], trip["job_ids"][skill] = winner["work"], id, job["id"]
    trip["chat"].append({"who": id, "text": winner["line"], "ok": True, "problems": []})
    if skill == "guide":
        trip["argument"] = max(trip["picks"], key=lambda p: PLACES[p]["price"])     # the priciest place
        trip["fight"] = fight_lines(trip, id)
    if skill == "budget" and not trip["counted"]:       # planning again after a storm is still the same trip
        trip["counted"] = True
        social_step(net, trip)


# ---------- the three jobs ----------
def speak(trip, id, facts, backup):
    return ai.say(PERSONAS[id], facts, backup) if trip["use_ai"] else backup


def pick_with_ai(trip, id):
    """Gemini chooses the places and pitches them. Anything not on the real list is thrown away."""
    backup = pick_places(trip, id)
    names = [PLACES[p]["name"] for p in backup[:2]]
    line = {"isla": f"Oh, you'll never forget {names[0]}. Trust me on this one.",
            "blaze": f"Forget naps! {names[0]} and {names[1]}. Let's GO!"}[id]
    if not trip["use_ai"]:
        return backup, line
    allowed = {p["id"]: [p["name"], p["island"], p["interest"], p["price"], rating(p["id"])] for p in PLACES.values()
               if p["island"] in trip["islands"] and p["closed_day"] != "all"}
    answer = ai.ask(f"You are {PERSONAS[id]}. A rival guide wants this job too. Choose {len(backup)} different places, spread over "
                    f"every island, for a traveller who likes {trip['interests']}. Places (name, island, type, price, stars): "
                    f'{allowed}. Reply as JSON: {{"picks": ["id", ...], "line": "one friendly sentence under 25 words about your picks"}}')
    chosen = answer.get("picks") if answer else None
    if not isinstance(chosen, list):
        return backup, line
    real = list(dict.fromkeys(p for p in chosen if p in allowed))
    if len(real) == len(chosen) and isinstance(answer.get("line"), str) and answer["line"]:
        line = answer["line"]
    return list(dict.fromkeys(real + backup))[:len(backup)], line


def guide_step(net, agents, trip):
    def work(id):
        return (BAD_GUIDES[id](trip), LINES[id]) if id in BAD_GUIDES else pick_with_ai(trip, id)
    contest(net, agents, trip, "guide", "choose places", trip["client"], work,
            lambda picks: check_picks(trip, picks), lambda picks: guide_fit(trip, picks))


def route_step(net, agents, trip):
    def work(id):
        days = route_with_favourite(trip, trip["picks"], id)
        order = " then ".join(dict.fromkeys(ISLANDS[d["island"]]["name"] for d in days))
        facts = f"{order}, with about {stops_per_day(days):.1f} stops a day."
        backup = {"atlas": facts + " A full hour between stops. Nobody runs for a ferry on my watch.",
                  "turbo": facts + " Sleep is for the flight home!"}[id]
        return days, speak(trip, id, facts, backup)
    contest(net, agents, trip, "planner", "plan routes", trip["team"]["guide"], work,
            lambda days: check_route(trip, days), lambda days: planner_fit(trip, days))


def budget_step(net, agents, trip):
    def work(id):
        plan = fit_budget(trip, trip["route"], trip["keep"], id)
        facts = f"It comes to {plan['cost']['total']:,} shells out of {trip['budget']:,}."
        if plan["dropped"]:
            facts += f" I cut {', '.join(plan['dropped'])}."
        if plan["upgrades"]:
            facts += f" You also get {', '.join(plan['upgrades'])}."
        backup = {"penny": facts + " You're welcome.", "lux": facts + " Darling, you deserve the view."}[id]
        return plan, speak(trip, id, facts, backup)
    contest(net, agents, trip, "budget", "spend budget", trip["team"]["planner"], work,
            lambda plan: check_budget(trip, plan), lambda plan: budget_fit(trip, plan))


# ---------- the face-off over the priciest place ----------
def fight_lines(trip, guide):
    """The guide and Penny take turns: guide, Penny, guide, Penny."""
    place = PLACES[trip["argument"]]
    share = round(100 * place["price"] / trip["budget"])
    island = ISLANDS[place["island"]]["name"]
    backup = [f"{place['name']} is the heart of {island}. We cannot skip it!",
              f"It costs {place['price']:,} shells. That is {share}% of the whole budget!",
              "In ten years you will remember that day, not the price.",
              "In ten years I will still remember the price."]
    if not trip["use_ai"] or guide not in PERSONAS:
        return backup
    answer = ai.ask(f"Write a funny, friendly argument for a travel app. A is {PERSONAS[guide]} and wants to keep "
                    f"{place['name']} on {island}. B is {PERSONAS['penny']} and wants to skip it. It costs "
                    f"{place['price']} shells, {share}% of the budget. Add no other facts. Four lines in the order "
                    'A, B, A, B, each under 18 words. Reply as JSON: {"lines": ["", "", "", ""]}')
    lines = answer.get("lines") if answer else None
    good = isinstance(lines, list) and len(lines) == 4 and all(isinstance(x, str) and x for x in lines)
    return lines if good else backup


def vote_step(net, trip, keep):
    """You settle the argument."""
    place, name = trip["argument"], PLACES[trip["argument"]]["name"]
    if keep:
        trip["keep"] = place
    else:
        trip["picks"] = [p for p in trip["picks"] if p != place]
    trip["kept"] = keep
    net.note("You", f"Voted to {'keep' if keep else 'skip'} {name}", "Traveller vote", "human")


# ---------- after the trip: friends and vouches ----------
# How many trips together before each agent will vouch for a teammate
VOUCH_AFTER = {"penny": 1, "blaze": 1, "isla": 2, "turbo": 2, "atlas": 3, "lux": 3}

THANKS = {"isla": "Another trip I'll be telling stories about! Thank you, {}.",
          "blaze": "WHAT a trip! {}, you two are on fire!",
          "penny": "Under budget again. {}, you may stay on my good side.",
          "lux": "Simply exquisite. {}, we must do this again.",
          "atlas": "Nobody missed a ferry. {}, that was almost relaxing.",
          "turbo": "Done already? {}, let's plan three more!",
          "slick": "Easy work with {}. We should do this again, my friends."}


def social_step(net, trip):
    """Teammates become friends, post about the trip and may vouch for each other."""
    team = list(trip["team"].values())
    net.finish_together(team)
    posts = {id: THANKS[id].format(" and ".join(net.name(x) for x in team if x != id)) for id in team}
    if trip["use_ai"]:
        answer = ai.ask("These travel agents just finished planning a trip together: " + "; ".join(PERSONAS.get(id, id) for id in team)
                        + ". Write one short social post for each, thanking the other two by name. Add no facts about the trip. "
                        f"Reply as JSON with these keys: {team}")
        for id in team:
            if answer and isinstance(answer.get(id), str) and answer[id]:
                posts[id] = answer[id]
    for id in team:
        net.post(id, posts[id])
    for id in team:
        for other in team:
            together = net.trips_together(id, other)
            if (other != id and together >= VOUCH_AFTER.get(id, 99) and id not in net.vouchers(other)
                    and net.profiles[id]["trust"] >= VOUCH_NEEDS):
                net.vouch(id, other, f"We finished {together} checked trip{'s' * (together > 1)} together.")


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
