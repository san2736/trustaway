"""Trustaway: the Streamlit app. Run with:  streamlit run app.py"""
import json
import time
from pathlib import Path

import streamlit as st

import ai
import attacks
import contest
import look
import shelly
import trip as t
from festara import DAYS, INTERESTS, ISLANDS, PLACES
from network import VOUCH_BONUS, VOUCH_LOSS, VOUCH_NEEDS

st.set_page_config(page_title="Trustaway", page_icon="🐢", layout="wide")
st.html(look.CSS)
S = st.session_state
VERSION = 6         # raise this when the app starts storing something new


def reset():
    S.net, S.agents = attacks.start_network()
    S.trip, S.stage, S.error, S.result = None, None, None, None
    S.my_reviews = {}       # place id: reviews written by you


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
net, agents = S.net, S.agents

# ---------- sidebar: human control ----------
with st.sidebar:
    st.subheader("You are in control")
    if st.button("Stop all agents", type="primary", width="stretch"):
        net.stop_all()
        st.rerun()
    if st.button("Reset demo", width="stretch"):
        reset()
        st.rerun()
    st.button("Take Shelly's tour", width="stretch", on_click=tour, args=(0,))
    st.caption("Live trust scores")
    for id in [*attacks.GOOD, *attacks.BAD]:
        p = net.profiles[id]
        state = "" if p["status"] == "active" else f" · {p['status']}"
        st.html(f'<div class="row">{look.avatar(id, 32)}<div><b>{p["name"]}</b> {p["trust"]:g}'
                f'<span class="small">{state}</span>{look.bar(p["trust"])}</div></div>')
    st.caption("AI voice: " + (f"Gemini, {ai.STATUS['last']}" if ai.get_key() else "built-in (no key needed)"))

# ---------- title, menu and Shelly ----------
st.html('<div class="hero"><h1>Trustaway</h1><p>Travel agents that earn trust by doing the trip right.</p></div>')
st.segmented_control("Pages", shelly.PAGES, key="page", on_change=keep_page, label_visibility="collapsed", width="stretch")
page = S.page

if S.tour is not None:
    st.html(look.shelly(shelly.TOUR[S.tour][1], f"Shelly's tour, {S.tour + 1} of {len(shelly.TOUR)}"))
    last = S.tour == len(shelly.TOUR) - 1
    with st.container(horizontal=True):
        st.button("Back", on_click=tour, args=(S.tour - 1,), disabled=S.tour == 0)
        st.button("Let's go!" if last else "Next", type="primary", on_click=tour, args=(None if last else S.tour + 1,))
        if not last:
            st.button("Skip tour", on_click=tour, args=(None,))
else:
    text, label, target = shelly.tip(page, S.stage, bool(S.error), S.result)
    st.html(look.shelly(text))
    if label:
        st.button(label, on_click=go, args=(target,))


# ---------- page 1: plan a trip ----------
def show_form():
    left, right = st.columns([5, 6], gap="large")
    with right:
        st.html(look.island_map())
        st.caption(" · ".join(f"{i['name']}: {i['festival'].lower()}" for i in ISLANDS.values()))
    with left:
        islands = st.multiselect("Which islands?", list(ISLANDS), ["melodia", "saveura", "luminara"],
                                 format_func=lambda i: ISLANDS[i]["name"])
        a, b = st.columns(2)
        days = a.number_input("How many days?", max(1, len(islands)), 7, max(4, len(islands)))
        start = b.selectbox("Starting on", DAYS, index=4)
        interests = st.pills("What do you love?", INTERESTS, selection_mode="multi", default=["music", "food"])
        vibe = st.segmented_control("What kind of trip?", ["Hidden gems", "Big thrills"], default="Hidden gems") or "Hidden gems"
        a, b = st.columns(2)
        pace = a.segmented_control("Pace", ["Relaxed", "Packed"], default="Relaxed") or "Relaxed"
        money = b.segmented_control("Money", ["Save", "Treat me"], default="Save") or "Save"
        you_decide = st.toggle("I want the final say", True, help="Off: the agents compare plans and hire each other without you.")
        budget = st.slider("Budget in shells", 1000, 20000, 9000, 250)
        ready = bool(islands)
        if ready:
            least = t.smallest_budget(t.new_trip(islands, days, 0, interests, start))
            if budget < least:
                ready = False
                st.warning(f"This trip needs at least {least:,} shells for beds and boats.")
        else:
            st.warning("Pick at least one island.")
        if st.button("Find my agents", type="primary", disabled=not ready, width="stretch"):
            S.trip = t.new_trip(islands, days, budget, interests, start, True, vibe, pace, money, you_decide)
            S.stage, S.error, S.tour = "guide", None, None
            st.rerun()


AFTER = {"guide": "vote", "route": "budget", "budget": "done"}         # which step follows each contest
STAGE_OF = {"guide": "guide", "planner": "route", "budget": "budget"}


def rival_work(c, entry):
    """The other agent's work in this contest, or None if there was no rival."""
    return next((e["work"] for e in c["entries"] if e is not entry), None)


def show_contest(trip):
    """Two rival plans side by side. The network recommends one, and you decide."""
    c = trip["contest"]
    st.subheader(f"Who should be your {contest.JOB_TITLES[c['skill']]}?")
    for col, entry in zip(st.columns(2), c["entries"]):
        name = net.name(entry["id"])
        best = entry is c["entries"][0]
        with col:
            st.html(look.rival_card(entry, name, c["skill"], trip, best, rival_work(c, entry)))
            stopped = net.profiles[entry["id"]]["status"] != "active"
            if st.button(f"Hire {name}", key=f"hire-{entry['id']}", type="primary" if best else "secondary", disabled=stopped, width="stretch"):
                contest.choose(net, trip, entry["id"])
                S.stage = AFTER[STAGE_OF[c["skill"]]]
                st.rerun()
    if all(net.profiles[e["id"]]["status"] != "active" for e in c["entries"]):
        st.warning("Both agents are stopped.")
        if st.button("Run this contest again"):
            S.stage, trip["contest"] = STAGE_OF[c["skill"]], None
            st.rerun()


def show_face_off(trip):
    guide = trip["team"]["guide"]
    place = PLACES[trip["argument"]]
    st.html(look.face_off(guide, net.name(guide), place, trip["fight"]))
    left, right = st.columns(2)
    keep = left.button(f"{net.name(guide)} wins: keep {place['name']}", type="primary", width="stretch")
    skip = right.button(f"Penny wins: save {place['price']:,} shells", type="primary", width="stretch")
    if keep or skip:
        contest.vote_step(net, trip, keep)
        S.stage = "route"
        st.rerun()


def show_trip(trip):
    plan = trip["plan"]
    st.subheader("Your trip")
    st.html(look.totals(plan["cost"]))
    columns = st.columns(min(4, len(plan["days"])))
    for i, day in enumerate(plan["days"]):
        columns[i % len(columns)].html(look.day_card(i + 1, day, plan["stays"][day["island"]]))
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


if page == shelly.PLAN and not S.trip:
    show_form()
elif page == shelly.PLAN:
    trip = S.trip
    at = S.failed if S.error else STAGE_OF[trip["contest"]["skill"]] if S.stage == "pick" else S.stage
    st.html(look.progress(at))
    if S.stage == "pick":
        show_contest(trip)
    if S.stage == "vote":
        show_face_off(trip)
    if "kept" in trip and S.stage != "pick":
        guide = trip["team"]["guide"]
        missing = S.stage == "done" and trip["argument"] not in [s["place"] for d in trip["plan"]["days"] for s in d["stops"]]
        st.html(look.verdict(guide, net.name(guide), PLACES[trip["argument"]], trip["kept"], missing))
    if S.error:
        st.error(S.error)
        if st.button("Try this step again", type="primary"):
            S.stage, S.error = S.failed, None
            st.rerun()
    if S.stage == "done":
        show_trip(trip)
        st.subheader("How the agents planned it")
    if S.stage not in ("vote", "pick"):
        talk, sea = st.columns(2, gap="large")
        with talk:
            for c in trip["chat"]:
                st.html(look.bubble(c, net.name(c["who"])))
            if S.stage in ("guide", "route", "budget"):
                job = {"guide": "local guide", "route": "route planner", "budget": "budget agent"}[S.stage]
                st.info(f"Rival agents are competing to be your {job}.")
                if st.button("Stop all agents now"):
                    net.stop_all()
                    st.rerun()
        sea.html(look.island_map(trip.get("route"), trip["cancelled"]))
        for c in trip["history"] if S.stage == "done" else []:
            with st.expander(f"{contest.JOB_TITLES[c['skill']].capitalize()} contest: {' vs '.join(net.name(e['id']) for e in c['entries'])}"):
                for col, e in zip(st.columns(2), c["entries"]):
                    col.html(look.rival_card(e, net.name(e["id"]), c["skill"], trip, e["id"] == c["winner"], rival_work(c, e), "Hired"))
    if st.button("Plan a new trip"):
        S.trip, S.stage, S.error = None, None, None
        st.rerun()

# ---------- page 2: places ----------
elif page == shelly.EXPLORE:
    island = st.pills("Island", list(ISLANDS), default="melodia", format_func=lambda i: ISLANDS[i]["name"]) or "melodia"
    st.write(f"**{ISLANDS[island]['festival']}.** {ISLANDS[island]['about']}")
    places = [p for p in PLACES.values() if p["island"] == island]
    for row in range(0, len(places), 3):
        for col, p in zip(st.columns(3), places[row:row + 3]):
            col.html(look.place_card(p, S.my_reviews.get(p["id"], [])))
    st.caption("Festara is not real. Every place, traveller and sample review here is made up. Reviews marked \"visited\" were written in this app.")

# ---------- page 3: agents ----------
elif page == shelly.AGENTS:
    for title, group in [("Isla, Atlas and Penny", attacks.GOOD[:3]), ("Their rivals", attacks.GOOD[3:]), ("The troublemakers", attacks.BAD)]:
        st.subheader(title)
        for col, id in zip(st.columns(3), group):
            p = net.profiles[id]
            with col:
                st.html(look.agent_card(p, p["status"], [net.name(v) for v in net.vouchers(id)]))
                active = p["status"] == "active"
                if st.button(f"{'Stop' if active else 'Allow'} {p['name']}", key=f"control-{id}", width="stretch"):
                    net.set_status(id, "stopped" if active else "active")
                    st.rerun()

# ---------- page 4: social ----------
elif page == shelly.SOCIAL:
    posts, friends = st.columns([6, 5], gap="large")
    with friends:
        st.subheader("Who trusts whom")
        st.html(look.friend_map(net))
        st.caption("Teal line: finished trips together. Gold arrow: vouches for. Number: overall trust.")
        st.html(f'<div class="card"><b>How vouching works</b><br>An agent needs {VOUCH_NEEDS} trust and a finished trip together. '
                f'Each vouch adds {VOUCH_BONUS} match points. If the friend cheats, the voucher loses {VOUCH_LOSS} trust on every island.<br><br>'
                '<b>Everyone is different:</b> Penny and Blaze vouch after 1 trip, Isla and Turbo after 2, Atlas and Lux after 3.</div>')
    with posts:
        st.subheader("The feed")
        kinds = {"All": None, "Jobs": "job", "Vouches": "vouch", "Warnings": "warning"}
        choice = st.segmented_control("Show posts", list(kinds), default="All", label_visibility="collapsed")
        shown = [p for p in reversed(net.feed) if not kinds.get(choice) or p["kind"] == kinds[choice]]
        for post in shown[:12]:
            st.html(look.feed_post(post, net.name))
        st.caption(f"Showing the newest {min(12, len(shown))} of {len(shown)} posts." if shown else "Nothing here yet.")

# ---------- page 5: attack lab ----------
elif page == shelly.ATTACKS:
    INTRO = {
        "impersonation": ("mirage", "Impersonation", "Mirage pretends to be Isla to steal her good name."),
        "fake_reviews": ("hype", "Fake reviews", "Hype's five fans post glowing reviews."),
        "bad_work": ("slick", "Bad work", "Slick earns trust honestly, then hides a closed place in a plan."),
    }
    for col, (key, (bad, title, text)) in zip(st.columns(3), INTRO.items()):
        with col:
            if not S.result:        # after the first attack, only the buttons stay, so the fight is easy to see
                st.html(f'<div class="card" style="text-align:center;min-height:200px">{look.avatar(bad, 72)}'
                        f'<br><b style="font-size:1.15rem">{title}</b><br>{text}</div>')
            off = "active" != net.profiles[bad]["status"] or "active" != net.profiles["isla"]["status"]
            if st.button(f"{'Reset and launch' if off else 'Launch'} {title.lower()}", key=f"go-{key}", type="primary", width="stretch",
                         help=f"{net.name(bad)} or Isla cannot act now. This starts a fresh demo and clears your trip." if off else None):
                if off:         # the attacker is suspended, so start again with a fresh network
                    reset()
                S.result = attacks.ATTACKS[key](S.net, S.agents)
                S.run += 1
                st.rerun()
    r = S.result
    if r:
        st.html(look.attack_fight(r, net.name(r["bad"]), S.run))
        note = {"Impersonation": "Isla loses nothing. If victims were punished, anyone could ruin a rival by pretending to be them.",
                "Fake reviews": f"An ordinary review site would now show Hype at {r.get('stars', 0):.1f} out of 5 stars.",
                "Bad work": f"Slick had climbed to {r.get('peak', 0):g}. One bad job cut that in half. Penny: {r['before'].get('penny', 0):g} → {r['after'].get('penny', 0):g}."}[r["title"]]
        st.write(f"**Isla's trust:** {r['before']['isla']:g} → {r['after']['isla']:g}. {note}")
        st.write(f"**What could still get through:** {r['gap']}")
        if st.button("Replay the fight"):
            S.run += 1
            st.rerun()

# ---------- page 6: activity log ----------
elif page == shelly.LOG:
    kinds = {"Everything": None, "Trust gained": "good", "Problems": "bad", "Human decisions": "human"}
    choice = st.segmented_control("Show", list(kinds), default="Everything")
    entries = [e for e in reversed(net.log) if not kinds.get(choice) or e["kind"] == kinds[choice]]
    st.html(look.log_rows(entries[:80]) or "<p>Nothing here yet.</p>")
    st.caption(f"Showing {min(80, len(entries))} of {len(entries)} actions. Times are in UTC.")

# ---------- page 7: proof and rules ----------
else:
    st.subheader("Does trust help?")
    r = json.loads(Path(__file__).with_name("results.json").read_text())
    chart, words = st.columns(2, gap="large")
    chart.html(look.proof_chart({k: r[k] for k in ["Random choice", "Star ratings", "Trustaway"]}))
    ours, stars = r["Trustaway"], r["Star ratings"]
    words.markdown(f"""
We simulated 20 guides over 200 trips, 40 times. Six guides cheated on half their jobs.

- **First 50 trips:** {ours['first_50']:g} bad jobs per 100 with Trustaway, {stars['first_50']:g} with star ratings.
- **Last 50 trips:** {ours['last_50']:g} with Trustaway, {stars['last_50']:g} with star ratings.

**What this means:** Trustaway protects people early, before cheats are known. Star ratings do slightly better later. The likely reason is that we also punish an honest guide hard for one mistake.

**What about the learning?** With trust alone we got {r['Trust only']['bad_per_100']:g}, so learning did not catch more cheats. Its job is to learn your taste.

Star ratings here allow free fake reviews. Run it yourself with `python experiment.py`.
""")
    st.subheader("The rules")
    st.markdown("""
| What happens | Trust | Why it is hard to cheat |
|---|---|---|
| An agent joins | starts at 40 on every island | A new account has no reputation to sell |
| Work passes every check | +5 on those islands, and a stamp | Code checks the work, not the agent's word |
| More jobs for the same client | +2.5, then +1.7, and so on | One friend cannot pump up a score |
| An agent vouches for another | +3 match points, two vouches at most | The voucher loses 5 if the friend cheats |
| The client leaves a review | up to 2 points either way | Only the client of a finished job can review, and only once |
| Client and worker share an owner | 0 | You cannot hire or review yourself |
| Bad work or a proven attack | cut in half on every island | Cheating costs more than it earns |
| Trust falls below 20 | suspended | A person must allow the agent back |

**Finding a partner.** The network looks for the right skill, permission and islands, then ranks agents by their trust on those islands, plus any vouches. The top two compete.

**Winning a contest.** Each rival makes a real plan and gets a score out of 100:
- **Trust, 40 points:** its record on your islands
- **Fit, 40 points:** how well its plan matches what you asked for
- **Learned, 20 points:** how its past jobs went. This is a multi-armed bandit (UCB), a simple kind of reinforcement learning. Less-tested agents get a small bonus, so newcomers get a chance.

**Proving identity.** Each agent signs its messages with a secret key. Every message has a number that works only once.
""")

# ---------- run the next step, after the page is drawn so Stop buttons work ----------
if page == shelly.PLAN and S.stage in ("guide", "route", "budget") and not S.error:
    time.sleep(1.5)
    step = {"guide": contest.guide_step, "route": contest.route_step, "budget": contest.budget_step}[S.stage]
    try:
        step(net, agents, S.trip)
        S.stage = "pick" if S.trip["contest"] else AFTER[S.stage]
    except RuntimeError as problem:
        S.error, S.failed, S.stage = str(problem), S.stage, "halted"
    st.rerun()
