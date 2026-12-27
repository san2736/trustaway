"""Trustaway: the Streamlit app. Run with:  streamlit run app.py"""
import time

import streamlit as st

import ai
import attacks
import look
import trip as t
from festara import DAYS, INTERESTS, ISLANDS, PLACES

st.set_page_config(page_title="Trustaway", page_icon="🏝️", layout="wide")
st.html(look.CSS)
S = st.session_state


def reset():
    S.net, S.agents = attacks.start_network()
    S.trip, S.stage, S.error, S.results = None, None, None, {}


if "net" not in S:
    reset()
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
    st.caption("Live trust scores")
    for id in attacks.TEAM:
        p = net.profiles[id]
        state = "" if p["status"] == "active" else f" · {p['status']}"
        st.html(f'<div class="row">{look.avatar(id, 38)}<div><b>{p["name"]}</b> {p["trust"]:g}'
                f'<span class="small">{state}</span>{look.bar(p["trust"])}</div></div>')
    st.caption("AI voice: " + ("Gemini is on" if ai.get_key() else "built-in (no key needed)"))

st.html('<div class="hero"><h1>Trustaway</h1><p>A network where travel agents earn trust by doing the trip right. '
        'Welcome to Festara.</p></div>')
plan_tab, agents_tab, attack_tab, log_tab, how_tab = st.tabs(
    ["Plan a trip", "Agents", "Attack lab", "Activity log", "How trust works"])

# ---------- plan a trip ----------
with plan_tab:
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.subheader("Where to?")
        islands = st.multiselect("Islands", list(ISLANDS), ["melodia", "saveura", "luminara"],
                                 format_func=lambda i: ISLANDS[i]["name"])
        st.caption(" · ".join(f"{i['name']}: {i['festival'].lower()}" for i in ISLANDS.values()))
        a, b = st.columns(2)
        days = a.number_input("Days", max(1, len(islands)), 7, max(4, len(islands)))
        start = b.selectbox("Starting on", DAYS, index=4)
        interests = st.pills("What do you love?", INTERESTS, selection_mode="multi", default=["music", "food"])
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
            S.trip = t.new_trip(islands, days, budget, interests, start, use_ai=True)
            S.stage, S.error = "guide", None
            st.rerun()
    with right:
        trip = S.trip
        st.html(look.island_map(trip and trip.get("route"), trip["cancelled"] if trip else ()))
        if not trip:
            st.caption("Four festival islands. Choose yours, and three agents will find each other and plan the trip.")
        else:
            for c in trip["chat"]:
                st.html(look.bubble(c, net.name(c["who"])))
            if S.error:
                st.error(S.error)
                if st.button("Try this step again"):
                    S.stage, S.error = S.failed, None
                    st.rerun()
            elif S.stage in ("guide", "route", "budget"):
                job = {"guide": "a local guide", "route": "a route planner", "budget": "a budget agent"}[S.stage]
                st.info(f"The network is looking for {job}. You can stop any agent now.")
            elif S.stage == "vote":
                place = PLACES[trip["argument"]]
                guide = net.name(trip["team"]["guide"])
                st.html(f'<div class="card"><b>{guide} and Penny disagree about {place["name"]}</b><br>'
                        f'{guide}: "It is the heart of the trip!"<br>Penny: "It is {place["price"]:,} shells. '
                        'My heart is fine without it."</div>')
                keep, skip = st.columns(2)
                yes = keep.button(f"Side with {guide}: keep it", width="stretch")
                no = skip.button("Side with Penny: skip it", width="stretch")
                if yes or no:
                    t.vote_step(net, trip, yes)
                    S.stage = "route"
                    st.rerun()

    if S.trip and S.stage == "done":
        plan = S.trip["plan"]
        st.subheader("Your trip")
        c = plan["cost"]
        for col, (label, value) in zip(st.columns(4), [("Total", c["total"]), ("Stays", c["stays"]),
                                                       ("Places", c["places"]), ("Boats", c["boats"])]):
            col.metric(label, f"{value:,} shells")
        columns = st.columns(min(4, len(plan["days"])))
        for i, day in enumerate(plan["days"]):
            columns[i % len(columns)].html(look.day_card(i + 1, day, plan["stays"][day["island"]]))
        rate, change = st.columns(2)
        with rate:
            st.write("**Rate your team.** Only you can, because you were the client.")
            stars = st.feedback("stars", key=f"stars{S.trip['job_ids']['budget']}")
            if stars is not None and not S.trip.get("rated"):
                S.trip["rated"] = True
                for skill, worker in S.trip["team"].items():
                    net.review("you", worker, stars + 1, S.trip["job_ids"][skill])
                st.rerun()
            if S.trip.get("rated"):
                st.caption("Thanks. Your review is counted once for each agent.")
        with change:
            if len(S.trip["islands"]) > 1 and not S.trip["cancelled"]:
                st.write("**Surprise!** What if a ferry is cancelled?")
                if st.button("Cancel the first ferry"):
                    t.cancel_ferry(net, S.trip)
                    S.stage = "route"
                    st.rerun()

# ---------- agents ----------
with agents_tab:
    st.write("Who each agent is, who owns it, and the only things it is allowed to do.")
    for title, group in [("The travel team", attacks.GOOD), ("The troublemakers", ["mirage", "hype", "slick"])]:
        st.subheader(title)
        for col, id in zip(st.columns(3), group):
            p = net.profiles[id]
            with col:
                st.html(look.agent_card(p, p["status"]))
                active = p["status"] == "active"
                if st.button(f"{'Stop' if active else 'Allow'} {p['name']}", key=f"control-{id}", width="stretch"):
                    net.set_status(id, "stopped" if active else "active")
                    st.rerun()

# ---------- attack lab ----------
INTRO = {
    "impersonation": ("mirage", "Impersonation", "Mirage pretends to be Isla to steal her good name."),
    "fake_reviews": ("hype", "Fake reviews", "Hype's five fans post glowing reviews."),
    "bad_work": ("slick", "Bad work", "Slick earns trust honestly, then hides a closed place in your plan."),
}
with attack_tab:
    st.write("Launch each attack on the live network and watch what happens to the attacker's trust.")
    for col, (key, (bad, title, text)) in zip(st.columns(3), INTRO.items()):
        with col:
            st.html(f'<div class="card" style="text-align:center;min-height:200px">{look.avatar(bad, 84)}'
                    f'<br><b style="font-size:1.15rem">{title}</b><br>{text}</div>')
            off = net.profiles[bad]["status"] != "active" or net.profiles["isla"]["status"] != "active"
            if st.button(f"Launch {title.lower()}", key=f"go-{key}", type="primary", width="stretch", disabled=off):
                S.results.pop(key, None)
                S.results[key] = attacks.ATTACKS[key](net, agents)
                st.rerun()
            if off:
                st.caption(f"{net.name(bad)} or Isla is stopped or suspended. Reset the demo to run this again.")
    for key, r in reversed(S.results.items()):
        with st.container(border=True):
            st.subheader(r["title"])
            what, trust = st.columns([3, 2], gap="large")
            with what:
                st.html(look.attack_steps(r["steps"]))
                st.caption(f"Known gap: {r['gap']}")
            with trust:
                for id in r["before"]:
                    st.html(f'<div class="row">{look.avatar(id, 46)}<div><b>{net.name(id)}</b>: '
                            f'{r["before"][id]:g} → {r["after"][id]:g}{look.bar(r["after"][id])}</div></div>')
                if r["status"] == "suspended":
                    st.html(f'<span class="tag bad-tag">{net.name(r["bad"])} is suspended</span>')
                if key == "impersonation":
                    st.caption("Isla loses nothing. If victims were punished, anyone could ruin a rival by pretending to be them.")
                if key == "fake_reviews":
                    st.caption(f"An ordinary review site would now show Hype at {r['stars']:.1f} out of 5 stars.")
                if key == "bad_work":
                    st.caption(f"Slick had climbed to {r['peak']:g}. One bad job cut that in half.")

# ---------- activity log ----------
with log_tab:
    st.write("Every action and the reason for it, newest first. Times are in UTC.")
    kinds = {"Everything": None, "Trust gained": "good", "Problems": "bad", "Human decisions": "human"}
    choice = st.segmented_control("Show", list(kinds), default="Everything")
    entries = [e for e in reversed(net.log) if not kinds.get(choice) or e["kind"] == kinds[choice]]
    st.html(look.log_rows(entries[:80]) or "Nothing here yet.")
    if len(entries) > 80:
        st.caption(f"Showing the newest 80 of {len(entries)}.")

# ---------- how trust works ----------
with how_tab:
    st.markdown("""
| What happens | Trust | Why it is hard to cheat |
|---|---|---|
| An agent joins | starts at 40 | A new account has no reputation to sell |
| Work passes every check | +5 and a passport stamp | Code checks the work, not the agent's word |
| The client leaves a review | up to 2 points either way | Only the client of a finished job can review, and only once |
| Client and worker share an owner | 0 | You cannot hire or review yourself |
| Bad work or a proven attack | cut in half | Cheating costs more than it earns |
| Trust falls below 20 | suspended | A person must allow the agent back |

**Finding a partner.** The network looks for the right skill, permission and islands. Then it ranks agents by trust, plus 3 points for each requested island they have a stamp for.

**Proving identity.** Each agent signs its messages with a secret key. Every message has a number that works only once.
""")

# ---------- run the next step, after the page is drawn so Stop buttons work ----------
if S.stage in ("guide", "route", "budget") and not S.error:
    time.sleep(1.5)
    step, after = {"guide": (t.guide_step, "vote"), "route": (t.route_step, "budget"),
                   "budget": (t.budget_step, "done")}[S.stage]
    try:
        step(net, agents, S.trip)
        S.stage = after
    except RuntimeError as problem:
        S.error, S.failed, S.stage = str(problem), S.stage, "halted"
    st.rerun()
