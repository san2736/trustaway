"""Trustaway: the Streamlit app. Run with:  streamlit run app.py"""
import time

import streamlit as st

import ai
import attacks
import look
import shelly
import trip as t
from festara import DAYS, INTERESTS, ISLANDS, PLACES

st.set_page_config(page_title="Trustaway", page_icon="🐢", layout="wide")
st.html(look.CSS)
S = st.session_state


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


if "net" not in S:
    reset()
    S.run = 0
    tour(0)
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
    for id in attacks.TEAM:
        p = net.profiles[id]
        state = "" if p["status"] == "active" else f" · {p['status']}"
        st.html(f'<div class="row">{look.avatar(id, 38)}<div><b>{p["name"]}</b> {p["trust"]:g}'
                f'<span class="small">{state}</span>{look.bar(p["trust"])}</div></div>')
    st.caption("AI voice: " + ("Gemini is on" if ai.get_key() else "built-in (no key needed)"))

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
            S.stage, S.error, S.tour = "guide", None, None
            st.rerun()


def show_face_off(trip):
    guide = trip["team"]["guide"]
    place = PLACES[trip["argument"]]
    st.html(look.face_off(guide, net.name(guide), place, trip["fight"]))
    left, right = st.columns(2)
    keep = left.button(f"{net.name(guide)} wins: keep {place['name']}", type="primary", width="stretch")
    skip = right.button(f"Penny wins: save {place['price']:,} shells", type="primary", width="stretch")
    if keep or skip:
        t.vote_step(net, trip, keep)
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
                t.cancel_ferry(net, trip)
                S.stage = "route"
                st.rerun()


if page == shelly.PLAN and not S.trip:
    show_form()
elif page == shelly.PLAN:
    trip = S.trip
    st.html(look.progress(S.failed if S.error else S.stage))
    if S.stage == "vote":
        show_face_off(trip)
    if "kept" in trip:
        guide = trip["team"]["guide"]
        st.html(look.verdict(guide, net.name(guide), PLACES[trip["argument"]], trip["kept"]))
    if S.error:
        st.error(S.error)
        if st.button("Try this step again", type="primary"):
            S.stage, S.error = S.failed, None
            st.rerun()
    if S.stage == "done":
        show_trip(trip)
        st.subheader("How the agents planned it")
    if S.stage != "vote":
        talk, sea = st.columns(2, gap="large")
        with talk:
            for c in trip["chat"]:
                st.html(look.bubble(c, net.name(c["who"])))
            if S.stage in ("guide", "route", "budget"):
                job = {"guide": "a local guide", "route": "a route planner", "budget": "a budget agent"}[S.stage]
                st.info(f"The network is looking for {job}.")
                if st.button("Stop all agents now"):
                    net.stop_all()
                    st.rerun()
        sea.html(look.island_map(trip.get("route"), trip["cancelled"]))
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

# ---------- page 4: attack lab ----------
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
                "Bad work": f"Slick had climbed to {r.get('peak', 0):g}. One bad job cut that in half."}[r["title"]]
        st.write(f"**Isla's trust:** {r['before']['isla']:g} → {r['after']['isla']:g}. {note}")
        st.write(f"**What could still get through:** {r['gap']}")
        if st.button("Replay the fight"):
            S.run += 1
            st.rerun()

# ---------- page 5: activity log ----------
elif page == shelly.LOG:
    kinds = {"Everything": None, "Trust gained": "good", "Problems": "bad", "Human decisions": "human"}
    choice = st.segmented_control("Show", list(kinds), default="Everything")
    entries = [e for e in reversed(net.log) if not kinds.get(choice) or e["kind"] == kinds[choice]]
    st.html(look.log_rows(entries[:80]) or "<p>Nothing here yet.</p>")
    st.caption(f"Showing {min(80, len(entries))} of {len(entries)} actions. Times are in UTC.")

# ---------- how trust works ----------
else:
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
if page == shelly.PLAN and S.stage in ("guide", "route", "budget") and not S.error:
    time.sleep(1.5)
    step, after = {"guide": (t.guide_step, "vote"), "route": (t.route_step, "budget"),
                   "budget": (t.budget_step, "done")}[S.stage]
    try:
        step(net, agents, S.trip)
        S.stage = after
    except RuntimeError as problem:
        S.error, S.failed, S.stage = str(problem), S.stage, "halted"
    st.rerun()
