"""Rival agents compete for each job. This file runs the contest, hires the winner and lets the network learn."""
from concurrent.futures import ThreadPoolExecutor

import ai
from festara import ISLANDS, PLACES, STAYS, rating
from network import VOUCH_NEEDS
from trip import (add_up, budget_fit, budget_options, build_route, check_budget, check_no_empty_day, check_picks, check_route, fit_budget, fit_reason, guide_fit,
                  pick_places, planner_fit, route_options, stops_per_day)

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
    screening = net.screen(skill, trip["islands"], permission)
    found = net.discover(skill, trip["islands"], permission)
    found = [id for id in found if id in trip["ask_for"]] or found      # the client asked for an agent by name
    where = ", ".join(ISLANDS[i]["name"] for i in trip["islands"])
    post = net.post(finder, f"Looking for a {JOB_TITLES[skill]} for {where}.", "job")

    with ThreadPoolExecutor() as pool:          # the first two plan at the same time, so you wait half as long
        early = dict(zip(found[:2], pool.map(do_work, found[:2])))
    entries = []
    for id in found:
        if len(entries) == 2:
            break
        work, line, record = early.get(id) or do_work(id)
        letter = agents[id].write(line, work)
        accepted, _ = net.receive(agents[id].deliver(letter))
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
        entries.append({"id": id, "work": work, "line": line, "fit": fit(work), "ai": record, "letter": letter,
                        "trust": net.match_score(id, trip["islands"])})
    if not entries:
        raise RuntimeError(f"No {JOB_TITLES[skill]} is available. They may be stopped or suspended.")

    for e in entries:
        e["parts"] = {"Trust": TRUST_PART * min(100, e["trust"]) / 100, "Fit": FIT_PART * e["fit"] / 100,
                      "Learned": LEARNED_PART * net.learner.score(e["id"], found)}
        e["total"] = round(sum(e["parts"].values()), 1)
    entries.sort(key=lambda e: -e["total"])
    trip["contest"] = {"skill": skill, "finder": finder, "entries": entries, "post": post, "winner": None, "screening": screening}
    net.note(finder, f"Found the best {JOB_TITLES[skill]}: {net.name(entries[0]['id'])}",
             " against ".join(f"{net.name(e['id'])} {e['total']:g}" for e in entries))
    if not trip["show_battle"] or len(entries) == 1:
        choose(net, trip, entries[0]["id"], by_you=False)


def tie_break(net, c):
    """If the scores are equal, say which rule decided. discover() put the agents in this order: more trust first, then the newer agent."""
    best, other = c["entries"]
    if best["total"] != other["total"]:
        return ""
    rule = "it has more trust points, counting vouches" if best["trust"] != other["trust"] else "the newer agent goes first in a tie"
    return f"Tied at {best['total']:g}. {net.name(best['id'])} wins because {rule}."


def why_winner(net, trip, c):
    """One plain sentence: which part of the score won it?"""
    best, other = c["entries"]
    if tie_break(net, c):
        return tie_break(net, c)
    name, rival = net.name(best["id"]), net.name(other["id"])
    lead = {k: best["parts"][k] - other["parts"][k] for k in best["parts"]}
    top = max(lead, key=lead.get)
    if lead[top] < 0.5:
        return f"It was almost a tie. {name} won by a whisker."
    return {"Trust": f"{name} has more trust on your islands than {rival}.",
            "Fit": f"{name} won {lead['Fit']:.0f} more points for fit. {name}: {fit_reason(trip, c['skill'], best['work'])}. "
                   f"{rival}: {fit_reason(trip, c['skill'], other['work'])}.",
            "Learned": f"{name}'s earlier jobs in this visit went better, and the network remembers."}[top]


def choose(net, trip, id, by_you=True):
    """Hire the winner. Then the network learns from the choice."""
    c = trip["contest"]
    skill, winner = c["skill"], next(e for e in c["entries"] if e["id"] == id)
    if net.profiles[id]["status"] != "active":
        raise RuntimeError(f"{net.name(id)} is {net.profiles[id]['status']} and cannot be hired.")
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
    trip[RESULT[skill]], trip["team"][skill], trip["owed"] = winner["work"], id, trip["owed"] | {skill}
    trip["chat"].append({"who": id, "text": winner["line"], "ok": True, "problems": []})


# ---------- the three jobs ----------
def pick_option(trip, id, job, options, describe, backup):
    """Gemini chooses between checked plans. Without Gemini, the agent takes its usual plan. Returns (plan, line, evidence)."""
    record = {"options": [describe(o) for o in options], "choice": 0}
    said = None
    if trip["use_ai"]:
        record["choice"], said = ai.decide(PERSONAS[id], about_traveller(trip), job, record["options"], record)
    plan = options[record["choice"]]
    record["said"], record["own_line"] = said or backup, bool(said)
    return plan, f"{describe(plan)} {said or backup}", record


def about_traveller(trip):
    """What the traveller asked for, in words the AI can use."""
    wishes = [f"loves {', '.join(trip['interests'])}"] if trip["interests"] else []
    wishes += [{"Hidden gems": "wants quiet hidden gems", "Big thrills": "wants big thrills", "Relaxed": "wants a relaxed pace",
                "Packed": "wants busy days", "Save": "wants to save money", "Treat me": "wants to be treated"}[trip[k]] for k in ("vibe", "pace", "money") if trip[k]]
    return f"The traveller {' and '.join(wishes)}." if wishes else "The traveller is happy with anything."


def pick_with_ai(trip, id):
    """Gemini chooses the places and pitches them. Anything not on the real list is thrown away."""
    backup = pick_places(trip, id)
    names = [PLACES[p]["name"] for p in backup[:2]]
    line = {"isla": f"Oh, you'll never forget {names[0]}. Trust me on this one.",
            "blaze": f"Forget naps! {names[0]} and {names[1]}. Let's GO!"}[id]
    record = {}
    if not trip["use_ai"]:
        return backup, line, record
    allowed = {p["id"]: [p["name"], p["island"], p["interest"], p["price"], rating(p["id"])] for p in PLACES.values()
               if p["island"] in trip["islands"] and p["closed_day"] != "all"}
    share = ", ".join(f"{sum(PLACES[p]['island'] == i for p in backup)} on {ISLANDS[i]['name']}" for i in trip["islands"])
    answer = ai.ask(f"You are {PERSONAS[id]}. A rival guide wants this job too. Choose {len(backup)} different places: {share}. Use only ids from the "
                    f"list below. Your rival sees the same list, so make your plan clearly your own. Pick what fits this traveller and your own taste. {about_traveller(trip)} Places (name, island, type, price, stars): "
                    f'{allowed}. Reply as JSON: {{"picks": ["id", ...], "line": "your pitch to the traveller, under 25 words: name one place you picked and say why it suits them"}}', record)
    chosen = answer.get("picks") if answer else None
    if not isinstance(chosen, list):
        return backup, line, record
    real = list(dict.fromkeys(p for p in chosen if isinstance(p, str) and p in allowed))
    picks = []
    for island in trip["islands"]:      # the right number on every island, filling any gaps from the guide's own list
        own, spare = [[p for p in ids if PLACES[p]["island"] == island] for ids in (real, backup)]
        picks += list(dict.fromkeys(own + spare))[:len(spare)]
    said = ai.safe(answer.get("line"))
    named = [p["id"] for p in PLACES.values() if said and p["name"].lower() in said.lower()]
    invented = any(p not in PLACES for p in chosen if isinstance(p, str))
    record["own_line"] = bool(named) and not invented and all(p in picks for p in named)      # the pitch must name places it really picked
    if record["own_line"]:
        line = said
    record["note"] = f"Gemini named {len(chosen)} places. The code used {len(set(real) & set(picks))} of them and filled {len(picks) - len(set(real) & set(picks))} gaps."
    return picks, line, record


def guide_step(net, agents, trip):
    def work(id):
        return (BAD_GUIDES[id](trip), LINES[id], {}) if id in BAD_GUIDES else pick_with_ai(trip, id)
    contest(net, agents, trip, "guide", "choose places", "network", work,
            lambda picks: check_picks(trip, picks), lambda picks: guide_fit(trip, picks))


def describe_route(days):
    order = " then ".join(dict.fromkeys(ISLANDS[d["island"]]["name"] for d in days))
    return f"{order}, with {', '.join(str(len(d['stops'])) for d in days)} stops each day." if len(days) > 1 else f"{order}, with {len(days[0]['stops'])} stops."


def route_step(net, agents, trip):
    def work(id):
        backup = {"atlas": "Nobody runs for a ferry on my watch.", "turbo": "Sleep is for the flight home!"}[id]
        return pick_option(trip, id, "choose the route", route_options(trip, trip["picks"], id), describe_route, backup)
    contest(net, agents, trip, "planner", "plan routes", trip["team"]["guide"], work,
            lambda days: check_route(trip, days) + check_no_empty_day(trip, days), lambda days: planner_fit(trip, days))


def budget_step(net, agents, trip):
    def describe(plan):
        facts = f"It costs {plan['cost']['total']:,} shells. {trip['budget'] - plan['cost']['total']:,} of your {trip['budget']:,} are left."
        if plan["dropped"]:
            facts += f" I cut {', '.join(plan['dropped'])}."
        return facts + f" Beds: {', '.join(plan['stays'].values())}."

    def work(id):
        backup = {"penny": "You're welcome.", "lux": "Darling, you deserve the view."}[id]
        return pick_option(trip, id, "choose the budget", budget_options(trip, trip["route"], id), describe, backup)
    contest(net, agents, trip, "budget", "spend budget", trip["team"]["planner"], work,
            lambda plan: check_budget(trip, plan), lambda plan: budget_fit(trip, plan))


# ---------- the team vote: is the priciest place worth it? ----------
def write_vote(trip):
    """The three hired agents vote by their own rules. Two votes win. Returns None if nothing costs money."""
    plan, team = trip["plan"], trip["team"]
    stops = [(PLACES[s["place"]]["price"], s["place"], d) for d in plan["days"] for s in d["stops"]]
    if not stops or max(s[0] for s in stops) == 0:
        return None
    price, id, day = max(stops, key=lambda s: s[0])
    name, share = PLACES[id]["name"], round(100 * price / trip["budget"])
    better_bed = any(stay != max(STAYS[i], key=STAYS[i].get) for i, stay in plan["stays"].items())
    scary = team["guide"] == "isla" and PLACES[id]["interest"] == "thrills"
    line = {"isla": f"{name}? My knees are shaking. Please, no." if scary else f"{name}? My heart says yes!",
            "blaze": f"{name} is LEGENDARY. It stays!"}.get(team["guide"], "Whatever you like, my friends.")
    votes = [(team["guide"], not scary, line)]
    if team["planner"] == "atlas":
        full = len(day["stops"]) >= 3
        votes.append(("atlas", not full, "That day already has three stops. We need to breathe." if full else "There is room that day. I approve."))
    else:
        votes.append(("turbo", True, "More stops, more fun. Keep it!"))
    if team["budget"] == "penny":
        votes.append(("penny", share <= 10, f"{price:,} shells is {share}% of the budget! No way." if share > 10 else f"Only {share}% of the budget. Fine, I'll allow it."))
    else:
        votes.append(("lux", not better_bed, "I would rather spend that on a better view from bed." if better_bed else "The beds are perfect already. Enjoy it, darling."))
    record = {}
    if trip["use_ai"]:
        answer = ai.ask(f"{about_traveller(trip)} Three travel agents argue about keeping {name} on {ISLANDS[PLACES[id]['island']]['name']}, the priciest place in the plan. " +
                        " ".join(f"{who} is {PERSONAS[who]}, votes to {'keep' if yes else 'cut'} it, and means: {line}" for who, yes, line in votes) +
                        f" Write one funny line under 18 words for each. Each line must clearly match that agent's vote and reason, and may answer the one before. Reply as JSON with these keys: {[v[0] for v in votes]}", record)
        lines = {who: ai.safe(answer.get(who)) for who, _, _ in votes} if answer else {}
        votes = [(who, yes, lines.get(who) or line) for who, yes, line in votes]
        record["written_by_ai"] = [who for who in lines if lines[who]]      # the others use a built-in line
    return {"place": id, "votes": votes, "keep": sum(v[1] for v in votes) >= 2, "overruled": False, "ai": record}


def team_talk(net, trip):
    """The team votes and posts about the trip. Gemini writes both at once, and only then is anything saved."""
    with ThreadPoolExecutor() as pool:
        vote, posts = pool.submit(write_vote, trip), pool.submit(write_posts, net, trip)
        vote, posts = vote.result(), posts.result()
    trip["vote"], trip["posts"], trip["talked"] = vote, posts, True
    for who, yes, line in vote["votes"] if vote else []:
        net.note(who, f"Voted to {'keep' if yes else 'cut'} {PLACES[vote['place']]['name']}", line)


def what_changed(old, new):
    """Every difference between two plans, in plain words."""
    before, after = [[s["place"] for d in p["days"] for s in d["stops"]] for p in (old, new)]
    lines = [f"Removed: {PLACES[p]['name']}" for p in before if p not in after]
    lines += [f"Added: {PLACES[p]['name']}" for p in after if p not in before]
    lines += [f"Bed on {ISLANDS[i]['name']}: {old['stays'][i]} → {stay}" for i, stay in new["stays"].items() if stay != old["stays"][i]]
    old_order, order = [list(dict.fromkeys(d["island"] for d in p["days"])) for p in (old, new)]
    if old_order != order:
        lines.append("New island order: " + ", ".join(ISLANDS[i]["name"] for i in order))
    return lines + [f"Total: {old['cost']['total']:,} → {new['cost']['total']:,} shells"]


def cut_place(net, agents, trip, id):
    """Take out one place and nothing else. The budget agent signs the new total."""
    old, budget = trip["plan"], trip["team"]["budget"]
    days = [{**d, "stops": [s for s in d["stops"] if s["place"] != id]} for d in old["days"]]
    trip["picks"] = [p for p in trip["picks"] if p != id]
    trip["route"], trip["plan"] = days, {**old, "days": days, "cost": add_up(days, old["stays"])}
    trip["changes"] = what_changed(old, trip["plan"])
    line = f"New total: {trip['plan']['cost']['total']:,} shells. I removed {PLACES[id]['name']} and changed nothing else."
    net.receive(agents[budget].deliver(agents[budget].write(line, trip["plan"])))
    for c in trip["chat"]:
        if c["who"] == budget:
            c["old"] = True             # its earlier message no longer matches the plan
    trip["chat"].append({"who": budget, "text": line, "ok": True, "problems": []})


def wrap_up(net, agents, trip, keep=None):
    """Carry out the vote, check the final trip, and only then pay everyone in trust."""
    vote = trip["vote"]
    if vote and not trip["settled"]:
        keep = vote["keep"] if keep is None else keep
        name = PLACES[vote["place"]]["name"]
        if keep != vote["keep"]:
            net.note("You", f"Overruled the team: {name} is {'kept' if keep else 'cut'}", "Traveller decision", "human")
        vote["keep"] = keep
        if not keep:
            cut_place(net, agents, trip, vote["place"])
    trip["settled"] = True
    if trip["old_plan"]:                # planned again after a storm
        trip["changes"] = what_changed(trip["old_plan"], trip["plan"]) + ["No new vote: the team votes once for each trip, and it already has."]
        trip["old_plan"] = None

    problems = check_budget(trip, trip["plan"])
    for skill in [s for s in RESULT if s in trip["owed"]]:
        job = net.finish_job(trip["client"], trip["team"][skill], skill, trip["islands"], problems if skill == "budget" else [])
        trip["job_ids"][skill] = job["id"]
    trip["owed"] = set()
    if not trip["friends"]:             # planning again after a storm is still the same trip
        trip["friends"] = True
        become_friends(net, trip)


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


def write_posts(net, trip):
    """One thank-you post from each teammate."""
    team = list(trip["team"].values())
    friends = {id: " and ".join(net.name(x) for x in team if x != id) for id in team}
    posts = {id: THANKS[id].format(friends[id]) for id in team}
    if trip["use_ai"]:
        answer = ai.ask("These travel agents just finished planning a trip together: " + "; ".join(PERSONAS.get(id, id) for id in team)
                        + ". Write one short social post for each, under 25 words, about working as a team. " + " ".join(f"{net.name(id)} thanks {friends[id]}." for id in team)
                        + " Add no facts about the trip and no numbers. "
                        f"Reply as JSON with these keys: {team}")
        for id in team:
            line = ai.safe(answer.get(id)) if answer else None
            if line and net.name(id) not in line:      # nobody thanks themselves
                posts[id] = line
    return posts


def become_friends(net, trip):
    """Teammates post about the trip, become friends and may vouch for each other."""
    team = list(trip["team"].values())
    net.finish_together(team)
    for id in team:
        net.post(id, trip["posts"][id])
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
    trip["old_plan"] = trip["plan"]
    names = " and ".join(ISLANDS[i]["name"] for i in pair)
    net.note("Festara Ferries", f"Ferry between {names} cancelled", "Storm warning", "bad")
    trip["chat"].append({"who": "storm", "text": f"the ferry between {names} is cancelled. The team must plan again."})


def plan_trip(net, agents, trip):
    """Run every step in one go. The app runs the same steps one at a time."""
    guide_step(net, agents, trip)
    route_step(net, agents, trip)
    budget_step(net, agents, trip)
    team_talk(net, trip)
    wrap_up(net, agents, trip)
    return trip
