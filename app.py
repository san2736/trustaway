"""Trustaway: the Streamlit app. Run with:  streamlit run app.py"""
import json
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import ai
import attacks
import battle
import contest
import evidence
import look
import shelly
import trip as t
from festara import DAYS, INTERESTS, ISLANDS, PLACES
from network import VOUCH_BONUS, VOUCH_LOSS, VOUCH_NEEDS

st.set_page_config(page_title="Trustaway", page_icon="🐢", layout="wide", initial_sidebar_state="collapsed")
st.html(look.CSS)
st.html(battle.CSS)
S = st.session_state
VERSION = 12         # raise this when the app starts storing something new
AFTER = {"guide": "route", "route": "budget", "budget": "clash"}        # which step follows each battle
STAGE_OF = {"guide": "guide", "planner": "route", "budget": "budget"}


def reset():
    S.net, S.agents = attacks.start_network()
    S.trip, S.stage, S.error, S.result, S.demo = None, None, None, None, None
    S.my_reviews = {}       # place id: reviews written by you


# The judge demo: a full trip, then each attack. (what to run, how many seconds to show it)
DEMO = [("impersonation", 9), ("fake_reviews", 17), ("bad_work", 17), ("trust_test", 12)]
ATTACK_NAMES = {"impersonation": "Impersonation", "fake_reviews": "Fake reviews", "bad_work": "Bad work", "trust_test": "Trust test"}


def start_demo():
    """Runs on its own, with the agents choosing each other."""
    reset()
    S.demo, S.tour, S.due, S.demo_over = 0, None, (None, 0), False
    S.trip = t.new_trip(["melodia", "saveura"], 3, 8000, ["music"], use_ai=True, vibe="Big thrills", pace="Relaxed", money="Save")
    S.stage = "guide"
    go(shelly.PLAN)


def launch(key):
    """Run one attack, or the trust test, and keep the result to show."""
    S.result = {"title": "Trust test", "contest": attacks.trust_test()} if key == "trust_test" else attacks.ATTACKS[key](S.net, S.agents)
    S.run += 1


def go(page):
    S.page = S.last_page = page


def tour(step):
    """Open a step of Shelly's tour. None closes it."""
    S.tour = step
    if step is not None:
        go(shelly.TOUR[step][0])


def keep_page():
    """Clicking the open page again would unselect it, so select it again."""
    S.page = S.last_page = S.page or S.last_page


if S.get("version") != VERSION:      # a new visitor, or a page left open from before an update
    reset()
    S.run = 0
    tour(0)
    S.version = VERSION              # set last, so a half-finished start runs again
if S.get("goto"):                    # a page change asked for by the demo
    go(S.goto)
    S.goto = None
net, agents = S.net, S.agents
names = {id: net.name(id) for id in attacks.TEAM}

# ---------- sidebar ----------
with st.sidebar:
    if st.button("Reset demo", width="stretch"):
        reset()
        st.rerun()
    st.button("Take Shelly's tour", width="stretch", on_click=tour, args=(0,))
    st.caption("AI voice: " + (f"Gemini, {ai.STATUS['last']}" if ai.get_key() else "built-in (no key needed)"))

# ---------- title, menu and Shelly ----------
st.html('<div class="hero"><h1>Trustaway</h1><p>A network where AI agents prove who they are and earn trust.</p></div>')
menu, stop = st.columns([9, 2], vertical_alignment="center")
menu.segmented_control("Pages", shelly.PAGES, key="page", on_change=keep_page, label_visibility="collapsed", width="stretch")
if stop.button("Stop all agents", width="stretch"):
    net.stop_all()
    st.rerun()
page = S.page

stopped = [p["name"] for p in net.profiles.values() if p["status"] == "stopped"]
if stopped:
    st.html(f'<div class="banner"><b>Stopped by you: {", ".join(stopped)}.</b> They cannot plan, vouch or send messages.</div>')
    if st.button("Allow all again"):
        net.allow_all()
        if S.error:                 # carry on from the step that was blocked
            S.stage, S.error = S.failed, None
        st.rerun()
if S.get("demo_over") and page == shelly.HOW:
    st.success("**Demo complete.** Three agents planned a trip, 3 attacks were blocked, and a bad record decided the last contest. Here is the proof that it helps.")
if S.demo is not None:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"**Judge demo, part {S.demo + 1} of {len(DEMO) + 1}:** " + ("the agents plan a trip and hire each other" if S.demo == 0 else ATTACK_NAMES[DEMO[S.demo - 1][0]]))
        if st.button("End the demo"):
            S.demo = None
            st.rerun()

text, label, target = shelly.tip(page, S.stage, bool(S.error), S.result)
if S.tour is not None:
    st.html(look.shelly(shelly.TOUR[S.tour][1], f"Shelly's tour, {S.tour + 1} of {len(shelly.TOUR)}"))
    last = S.tour == len(shelly.TOUR) - 1
    with st.container(horizontal=True):
        st.button("Back", on_click=tour, args=(S.tour - 1,), disabled=S.tour == 0)
        st.button("Let's go!" if last else "Next", type="primary", on_click=tour, args=(None if last else S.tour + 1,))
        if not last:
            st.button("Skip tour", on_click=tour, args=(None,))
elif not (page == shelly.PLAN and S.stage in ("battle", "pick", "clash", "clash_end")) and not (page == shelly.ATTACKS and S.result):      # leave room for the battles
    st.html(look.shelly(text))


# ---------- page: plan ----------
def ask_where():
    """Form 1 of 2."""
    left, right = st.columns([5, 6], gap="large")
    right.html(look.island_map())
    right.caption(" · ".join(f"{i['name']}: {i['festival'].lower()}" for i in ISLANDS.values()))
    with left:
        st.button("Run the 2-minute judge demo", on_click=start_demo, width="stretch", help="A trip and every attack, played automatically")
        islands = st.multiselect("Which islands?", list(ISLANDS), ["melodia", "saveura", "luminara"], format_func=lambda i: ISLANDS[i]["name"])
        a, b = st.columns(2)
        days = a.number_input("How many days?", max(1, len(islands)), 7, max(4, len(islands)))
        start = b.selectbox("Starting on", DAYS, index=4)
        budget = st.slider("Budget in shells", 1000, 20000, 9000, 250)
        least = t.smallest_budget(t.new_trip(islands, days, 0, [], start)) if islands else 0
        if not islands:
            st.warning("Pick at least one island.")
        elif budget < least:
            st.warning(f"This trip needs at least {least:,} shells for beds and boats.")
        if st.button("Next: your style", type="primary", disabled=not islands or budget < least, width="stretch"):
            S.basics = dict(islands=islands, days=days, budget=budget, start=start)
            S.stage, S.tour = "style", None
            st.rerun()
    st.caption("Trustaway is the network. Festara is a made-up country to test it in. Every visit is a fresh demo: trust and history start again when you refresh.")


def ask_style():
    """Form 2 of 2. Nothing is chosen in advance, so no agent gets a head start."""
    _, middle, _ = st.columns([1, 20, 1])
    with middle:
        interests = st.pills("What do you love?", INTERESTS, selection_mode="multi")
        a, b, c = st.columns([6, 5, 5])
        vibe = a.segmented_control("Kind of trip", ["Hidden gems", "Big thrills"], width="stretch")
        pace = b.segmented_control("Pace", ["Relaxed", "Packed"], width="stretch")
        money = c.segmented_control("Money", ["Save", "Treat me"], width="stretch")
        you_decide = st.toggle("I want the final say", False)
        st.caption("**Off:** the agents find and hire each other. **On:** you confirm each choice.")
        with st.container(horizontal=True):
            if st.button("Back"):
                S.stage = None
                st.rerun()
            if st.button("Let them battle!", type="primary"):
                S.due = (None, 0)
                S.trip = t.new_trip(interests=interests, use_ai=True, vibe=vibe, pace=pace, money=money, you_decide=you_decide, **S.basics)
                S.stage, S.error = "guide", None
                st.rerun()


def rival_work(c, entry):
    """The other agent's work in this contest, or None if there was no rival."""
    return next((e["work"] for e in c["entries"] if e is not entry), None)


def show_plans(c, trip, label):
    for col, e in zip(st.columns(2), c["entries"]):
        col.html(look.rival_card(e, names[e["id"]], c["skill"], trip, e["id"] == (c["winner"] or c["entries"][0]["id"]), rival_work(c, e), label))


def hire(trip, id, by_you):
    skill = trip["contest"]["skill"]
    S.stage = AFTER[STAGE_OF[skill]]        # first, so a second click cannot hire twice
    try:
        contest.choose(net, trip, id, by_you)
    except RuntimeError as problem:         # someone stopped this agent during the battle
        S.error, S.failed, S.stage, trip["contest"] = str(problem), STAGE_OF[skill], "halted", None
    st.rerun()


def proposals(c, trip):
    return {e["id"]: evidence.mini_plan(e, c["skill"], trip, rival_work(c, e)) for e in c["entries"]}


def show_battle(trip):
    """The fight plays first. Then you keep the winner or choose the other agent."""
    c = trip["contest"]
    fighting = S.stage == "battle"
    st.write(f"**Who gets the {contest.JOB_TITLES[c['skill']]} job?** {text}")
    if fighting:
        st.html(look.shortlist(c["screening"], net.name))
        st.html(battle.rival_battle(c["entries"], names, under=proposals(c, trip), tie=contest.tie_break(net, c)))
        if st.button("Skip the fight"):
            S.stage = "pick"
            st.rerun()
        return
    best, other = c["entries"]
    st.write(f"**Why?** {contest.why_winner(net, trip, c)}")
    with st.container(horizontal=True):
        if st.button(f"Continue with {names[best['id']]}", type="primary"):
            hire(trip, best["id"], True)
        if st.button(f"I prefer {names[other['id']]}"):
            hire(trip, other["id"], True)
    st.html(battle.rival_battle(c["entries"], names, still=True, under=proposals(c, trip), tie=contest.tie_break(net, c)))
    st.html(look.shortlist(c["screening"], net.name))
    with st.expander("See the evidence"):
        evidence.show_contest(c, trip, net)
    with st.expander("Compare the two plans"):
        show_plans(c, trip, "Winner")


def show_team_vote(trip):
    vote, place = trip["vote"], PLACES[trip["vote"]["place"]]
    fighting = S.stage == "clash"
    split = len({v[1] for v in vote["votes"]}) == 2
    st.write(f"**Your team disagrees!** {text}" if split else
             f"**Your team agrees.** All three want to {'keep' if vote['keep'] else 'cut'} the priciest place. You can still overrule them.")
    if fighting:
        st.html(battle.team_battle(vote, place, names))
        if st.button("Skip the vote"):
            S.stage = "clash_end"
            st.rerun()
        return
    with st.container(horizontal=True):
        if st.button("Accept the vote", type="primary"):
            S.stage = "done"
            contest.wrap_up(net, agents, trip)
            st.rerun()
        if st.button(f"Overrule: {'cut' if vote['keep'] else 'keep'} it"):
            S.stage = "done"
            contest.wrap_up(net, agents, trip, not vote["keep"])
            st.rerun()
    st.html(battle.team_battle(vote, place, names, still=True))


def waiting_text(trip):
    """Says who is working and on what."""
    if S.stage == "clash":
        return f"{', '.join(names[i] for i in trip['team'].values())} are talking over your plan..."
    skill, permission, doing = {"guide": ("guide", "choose places", "choosing places"), "route": ("planner", "plan routes", "building your days"),
                                "budget": ("budget", "spend budget", "pricing beds, boats and places")}[S.stage]
    team = [net.name(i) for i in net.discover(skill, trip["islands"], permission)[:2]]
    return f"{' and '.join(team) or 'Nobody'} {'are' if len(team) == 2 else 'is'} {doing}..."


def show_trip(trip):
    plan = trip["plan"]
    st.html(look.change_box(trip["changes"]) or "<span></span>")
    days_tab, team_tab, more_tab = st.tabs(["Day by day", "Your team", "Rate and change"])
    with days_tab:
        st.html(look.travel_check(trip["team"], names, plan["days"]))
        st.html(look.totals(plan["cost"]))
        columns = st.columns(min(4, len(plan["days"])))
        for i, day in enumerate(plan["days"]):
            columns[i % len(columns)].html(look.day_card(i + 1, day, plan["stays"][day["island"]]))
    with team_tab:
        talk, sea = st.columns(2, gap="large")
        for c in trip["chat"]:
            talk.html(look.bubble(c, net.name(c["who"])))
        sea.html(look.island_map(trip["route"], trip["cancelled"]))
        for c in trip["history"]:
            with sea.expander(f"{' vs '.join(names[e['id']] for e in c['entries'])}: plans and evidence"):
                show_plans(c, trip, "Hired")
                evidence.show_contest(c, trip, net)
    with more_tab:
        rate, write, change = st.columns(3, gap="medium")
        with rate:
            st.write("**Rate your team.** Only you can, because you were the client.")
            stars = st.feedback("stars", key=f"stars{trip['job_ids']['budget']}")
            if stars is not None and not trip.get("rated"):
                trip["rated"] = True
                for skill, worker in trip["team"].items():
                    net.review("you", worker, stars + 1, trip["job_ids"][skill])
                    net.learner.add(worker, stars / 4)          # 1 star is 0, 5 stars is 1
                st.rerun()
            if trip.get("rated"):
                st.caption("Thanks. Your review is counted once for each agent.")
        with write:
            visited = list(dict.fromkeys(s["place"] for d in plan["days"] for s in d["stops"] if s["place"] not in S.my_reviews))
            if visited:
                with st.form("place_review", clear_on_submit=True):
                    st.write("**Review a place** from this trip.")
                    id = st.selectbox("Place", visited, format_func=lambda i: PLACES[i]["name"])
                    stars = st.feedback("stars", key="place_stars")
                    words = st.text_input("What was it like?", max_chars=120)
                    if st.form_submit_button("Post review"):
                        if stars is None or not words.strip():
                            st.warning("Add stars and a few words.")
                        else:
                            S.my_reviews[id] = [("You", stars + 1, words.strip())]
                            net.note("You", f"Reviewed {PLACES[id]['name']}", f"{stars + 1} stars after a checked trip", "human")
                            st.rerun()
            if S.my_reviews:
                st.caption(f"Posted: {', '.join(PLACES[i]['name'] for i in S.my_reviews)}. See them on the Places page.")
        with change:
            if len(trip["islands"]) > 1 and not trip["cancelled"]:
                st.write("**Surprise!** What if a ferry is cancelled?")
                if st.button("Cancel the first ferry"):
                    contest.cancel_ferry(net, trip)
                    S.stage = "route"
                    st.rerun()


if page == shelly.PLAN and S.stage is None:
    ask_where()
elif page == shelly.PLAN and S.stage == "style":
    ask_style()
elif page == shelly.PLAN:
    trip = S.trip
    at = S.failed if S.error else STAGE_OF[trip["contest"]["skill"]] if trip["contest"] else S.stage.replace("_end", "")
    st.html(look.progress(at))
    if S.error:
        st.error(S.error)
        if st.button("Try this step again", type="primary"):
            S.stage, S.error = S.failed, None
            st.rerun()
    elif S.stage in ("battle", "pick"):
        show_battle(trip)
    elif S.stage in ("clash", "clash_end") and trip["vote"]:
        show_team_vote(trip)
    elif S.stage == "done":
        show_trip(trip)
    else:
        if trip["chat"] and trip["chat"][-1]["who"] == "storm":
            st.html(look.bubble(trip["chat"][-1], ""))
        st.info(waiting_text(trip), icon="⏳")
    if S.stage in ("done", "halted") and st.button("Plan a new trip"):
        S.trip, S.stage, S.error = None, None, None
        st.rerun()

# ---------- page: places ----------
elif page == shelly.EXPLORE:
    island = st.pills("Island", list(ISLANDS), default="melodia", format_func=lambda i: ISLANDS[i]["name"], label_visibility="collapsed") or "melodia"
    st.write(f"**{ISLANDS[island]['festival']}.** {ISLANDS[island]['about']}")
    places = [p for p in PLACES.values() if p["island"] == island]
    for row in range(0, len(places), 3):
        for col, p in zip(st.columns(3), places[row:row + 3]):
            col.html(look.place_card(p, S.my_reviews.get(p["id"], [])))
    st.caption("Festara is not real. Every place, traveller and sample review here is made up. Reviews marked \"visited\" were written in this app.")

# ---------- page: agents ----------
elif page == shelly.AGENTS:
    cards_tab, feed_tab, friends_tab, log_tab = st.tabs(["Profiles", "Feed", "Friends", "Activity log"])
    with cards_tab:
        st.caption("Every honest agent starts with two practice trips, which are sample history. A caught cheat stays suspended until you review it and press Allow.")
        groups = {"Isla, Atlas and Penny": attacks.GOOD[:3], "Blaze, Turbo and Lux": attacks.GOOD[3:], "Troublemakers": attacks.BAD}
        group = st.pills("Group", list(groups), default="Isla, Atlas and Penny", label_visibility="collapsed") or "Isla, Atlas and Penny"
        for col, id in zip(st.columns(3), groups[group]):
            p = net.profiles[id]
            with col:
                st.html(look.agent_card(p, p["status"], [net.name(v) for v in net.vouchers(id)]))
                active = p["status"] == "active"
                if st.button(f"{'Stop' if active else 'Review and allow' if p['status'] == 'suspended' else 'Allow'} {p['name']}", key=f"control-{id}", width="stretch"):
                    net.set_status(id, "stopped" if active else "active")
                    st.rerun()
    with feed_tab:
        kinds = {"All": None, "Jobs": "job", "Vouches": "vouch", "Warnings": "warning"}
        choice = st.segmented_control("Show posts", list(kinds), default="All", label_visibility="collapsed")
        shown = [p for p in reversed(net.feed) if not kinds.get(choice) or p["kind"] == kinds[choice]]
        left, right = st.columns(2)
        for i, post in enumerate(shown[:8]):
            (right if i % 2 else left).html(look.feed_post(post, net.name))
        st.caption(f"Showing the newest {min(8, len(shown))} of {len(shown)} posts." if shown else "Nothing here yet.")
    with friends_tab:
        picture, words = st.columns([3, 2], gap="large")
        picture.html(look.friend_map(net))
        picture.caption("Teal line: finished trips together. Gold arrow: vouches for. Number: overall trust.")
        words.html(f'<div class="card"><b>How vouching works</b><br>An agent needs {VOUCH_NEEDS} trust and a finished trip together. '
                   f'Each vouch adds {VOUCH_BONUS} match points. If the friend cheats, the voucher loses {VOUCH_LOSS} trust on every island.<br><br>'
                   '<b>Everyone is different:</b> Penny and Blaze vouch after 1 trip, Isla and Turbo after 2, Atlas and Lux after 3.</div>')
    with log_tab:
        kinds = {"Everything": None, "Trust gained": "good", "Problems": "bad", "Human decisions": "human"}
        choice = st.segmented_control("Show", list(kinds), default="Everything", label_visibility="collapsed")
        entries = [e for e in reversed(net.log) if not kinds.get(choice) or e["kind"] == kinds[choice]]
        zone = ZoneInfo(st.context.timezone or "UTC")
        st.html(look.log_rows(entries[:40], zone) or "<p>Nothing here yet.</p>")
        st.caption(f"Showing {min(40, len(entries))} of {len(entries)} actions, newest first. Times are in your own time zone ({zone.key}).")

# ---------- page: attacks ----------
elif page == shelly.ATTACKS:
    INTRO = {
        "impersonation": ("mirage", "Impersonation", "Mirage pretends to be Isla to steal her good name."),
        "fake_reviews": ("hype", "Fake reviews", "Hype's five fans post glowing reviews."),
        "bad_work": ("slick", "Bad work", "Slick earns trust honestly, then hides a closed place in a plan."),
    }
    if S.demo is None:
        scripted, own = st.tabs(["Scripted attacks", "Try to fake it yourself"])
        with own:
            evidence.fake_it(S)
    else:
        scripted = st.container()
    with scripted:
        for col, (key, (bad, title, text)) in zip(st.columns(3), INTRO.items() if S.demo is None else []):
            with col:
                if not S.result:        # after the first attack, only the buttons stay, so the fight is easy to see
                    st.html(f'<div class="card" style="text-align:center;min-height:200px">{look.avatar(bad, 72)}'
                            f'<br><b style="font-size:1.15rem">{title}</b><br>{text}</div>')
                off = "active" != net.profiles[bad]["status"] or "active" != net.profiles["isla"]["status"]
                if st.button(f"{'Reset and launch' if off else 'Launch'} {title.lower()}", key=f"go-{key}", type="primary", width="stretch",
                             help=f"{net.name(bad)} or Isla cannot act now. This starts a fresh demo and clears your trip." if off else None):
                    if off:         # the attacker is suspended, so start again with a fresh network
                        reset()
                    launch(key)
                    st.rerun()
        if S.demo is None and st.button("Launch trust test: a better plan from a less trusted agent", width="stretch"):
            launch("trust_test")
            st.rerun()
        r = S.result
        if r and "contest" in r:
            best, other = r["contest"]["entries"]
            st.write(f"**Slick was caught last week, then let back in.** This time its plan is honest and fits better. Does it win? (A separate test network.)")
            st.html(f'<div data-run="{S.run}">' + battle.rival_battle(r["contest"]["entries"], names, under=proposals(r["contest"], r["contest"]["trip"])) + "</div>")
            gain, cost = other["parts"]["Fit"] - best["parts"]["Fit"], best["parts"]["Trust"] - other["parts"]["Trust"]
            past = best["parts"]["Learned"] - other["parts"]["Learned"]
            st.write(f"**{names[other['id']]}'s bad record decided this.** Its better plan won it {gain:.0f} points, "
                     f"but it lost {cost:.0f} on trust and {past:.0f} on past jobs. {names[best['id']]} gets the job.")
            with st.expander("See the evidence"):
                evidence.show_contest(r["contest"], r["contest"]["trip"], r["contest"]["net"])
        elif r:
            st.html('<span class="tag info">Scripted attack</span> <span class="tag good">Real checks</span> <span class="small">The moves are planned. '
                    'The network does not know that, and checks them like any other message, review or job.</span>')
            st.html(look.attack_fight(r, net.name(r["bad"]), S.run, battle.attack_ring(r["bad"], net.name(r["bad"]), r["title"])))
            note = {"Impersonation": "Isla loses nothing. If victims were punished, anyone could ruin a rival by pretending to be them.",
                    "Fake reviews": f"An ordinary review site would now show Hype at {r.get('stars', 0):.1f} out of 5 stars.",
                    "Bad work": f"Slick had climbed to {r.get('peak', 0):g}. One bad job cut that in half. Penny: {r['before'].get('penny', 0):g} → {r['after'].get('penny', 0):g}."}[r["title"]]
            st.write(f"**Isla's trust:** {r['before']['isla']:g} → {r['after']['isla']:g}. {note}")
            st.write(f"**What could still get through:** {r['gap']}")
            if r.get("evidence"):
                with st.expander("See the evidence"):
                    evidence.show_letters(r["evidence"])
            if st.button("Replay the fight"):
                S.run += 1
                st.rerun()

# ---------- page: proof ----------
else:
    proof_tab, rules_tab = st.tabs(["Does trust help?", "The rules"])
    with proof_tab:
        r = json.loads(Path(__file__).with_name("results.json").read_text())
        chart, words = st.columns(2, gap="large")
        chart.html(look.proof_chart({k: r[k] for k in ["Random choice", "Star ratings", "Trustaway"]}))
        ours, stars = r["Trustaway"], r["Star ratings"]
        words.markdown(f"""
We simulated 20 guides over 200 trips, 40 times. Six guides cheated on half their jobs.

- **First 50 trips:** {ours['first_50']:g} bad jobs per 100 with Trustaway, {stars['first_50']:g} with star ratings.
- **Last 50 trips:** {ours['last_50']:g} with Trustaway, {stars['last_50']:g} with star ratings.

**What this means:** Trustaway protects people early, before cheats are known. Star ratings do slightly better later, once their averages have pushed most cheats down. The likely reason is that one mistake also suspends an honest guide. In real life a person would review it and let it back.

**What about the learning?** With trust alone we got {r['Trust only']['bad_per_100']:g}, so learning did not catch more cheats. Its job is to learn your taste.

Star ratings here allow free fake reviews. Run it yourself with `python experiment.py`.
""")
        words.markdown("""**What is real here?** Each agent has its own key, owner, permissions and strategy. Gemini picks the guides' places, chooses between
checked routes and budgets, and writes what the agents say. Fixed code finds agents, checks the work and sets trust, so no agent can score itself.
The attacks are scripted, but they go through the same checks as every other message.""")
    rules_tab.markdown("""
| What happens | Trust | Why it is hard to cheat |
|---|---|---|
| An agent joins | starts at 40 on every island | A new account has no reputation to sell |
| The **final** trip passes every check | +5 on those islands, and a stamp | Code checks the work, not the agent's word |
| More jobs for the same client | +2.5, then +1.7, and so on | One friend cannot pump up a score |
| An agent vouches for another | +3 match points, two vouches at most | The voucher loses 5 if the friend cheats |
| The client leaves a review | from +1 (5 stars) to -5 (1 star) | Only the client of a finished job can review, and only once |
| Client and worker share an owner | 0 | You cannot hire or review yourself |
| Bad work or a proven attack | cut in half on every island, and suspended | A person must review the agent before it can work again |

**Finding a partner.** The network looks for the right skill, permission and islands, then ranks agents by their trust on those islands, plus any vouches. The top two compete.

**Winning a contest.** Each rival makes a real plan and gets a score out of 100:
- **Trust, 40 points:** its record on your islands
- **Fit, 40 points:** how well its plan matches what you asked for
- **Learned, 20 points:** how its past jobs went. This is a multi-armed bandit (UCB), a simple kind of reinforcement learning. Less-tested agents get a small bonus, so newcomers get a chance.

**Proving identity.** Each agent signs its messages with a secret key. Every message has a number that works only once. Whoever delivers a message signs too, so the network knows who brought a fake one.
""")

if S.tour is None and label:
    st.button(label, on_click=go, args=(target,))

# ---------- the timer that moves a trip along ----------
def next_step(trip):
    """What happens when the time for the current step is up."""
    if S.stage in ("guide", "route", "budget"):
        try:
            {"guide": contest.guide_step, "route": contest.route_step, "budget": contest.budget_step}[S.stage](net, agents, trip)
            S.stage = "battle" if trip["contest"] else AFTER[S.stage]     # no battle if only one agent was left
        except RuntimeError as problem:
            S.error, S.failed, S.stage = str(problem), S.stage, "halted"
    elif S.stage == "battle" and trip["you_decide"]:
        S.stage = "pick"
    elif S.stage == "battle":
        hire(trip, trip["contest"]["entries"][0]["id"], False)
    elif S.stage == "clash" and trip["you_decide"]:
        S.stage = "clash_end"
    elif S.stage == "clash":
        S.stage = "done"
        contest.wrap_up(net, agents, trip)


@st.fragment(run_every=0.5)
def timer(trip):
    """Checks the clock twice a second. The rest of the page stays still, so every button keeps working."""
    if time.time() >= S.due[1]:
        next_step(trip)
        st.rerun()


if page == shelly.PLAN and S.trip and S.stage in ("guide", "route", "budget", "battle", "clash"):
    trip = S.trip
    if S.stage == "clash" and not trip["talked"]:
        contest.team_talk(net, trip)
        if trip["vote"]:
            st.rerun()
    if S.stage == "clash" and (not trip["vote"] or trip["settled"]):      # nothing to argue about, or they already voted
        S.stage = "done"
        contest.wrap_up(net, agents, trip)
        st.rerun()
    step = (S.stage, len(trip["history"]))
    if S.get("due", [None])[0] != step:         # a new step has started, so set its clock
        S.due = (step, time.time() + {"battle": battle.LENGTH + 0.6, "clash": battle.TEAM_LENGTH + 0.6}.get(S.stage, 0.8))
    timer(trip)


# ---------- the judge demo: move on to the next part ----------
def next_part():
    S.demo += 1
    if S.demo > len(DEMO):
        S.demo, S.goto, S.demo_over = None, shelly.HOW, True
        return
    S.goto = shelly.ATTACKS
    launch(DEMO[S.demo - 1][0])


@st.fragment(run_every=0.5)
def demo_timer():
    if time.time() >= S.due[1]:
        next_part()
        st.rerun()


if S.demo is not None and (S.demo > 0 or S.stage == "done"):
    if S.due[0] != ("demo", S.demo):
        S.due = (("demo", S.demo), time.time() + (10 if S.demo == 0 else DEMO[S.demo - 1][1]))
    demo_timer()
