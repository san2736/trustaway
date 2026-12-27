"""Shows the evidence behind the agents: the AI's real replies, the real signatures and how each score was added up."""
from html import escape

import streamlit as st

import attacks
import battle
import look
from contest import FIT_PART, LEARNED_PART, TRUST_PART
from trip import fit_reason


def label(record):
    """An honest label for one agent's choice."""
    if record.get("model"):
        note = "" if record.get("own_line") else ", built-in line"
        return f'<span class="tag good">Live Gemini, {record["seconds"]:.1f} s{note}</span>'
    return '<span class="tag info">Built-in choice, no AI</span>'


def mini_plan(entry, skill, trip, other):
    """The proposal, short enough to fit under a card while the battle plays."""
    return (f'<div class="proposal">{label(entry["ai"])}<div class="small">{look.plan_facts(skill, entry["work"], trip, other, short=True)}</div>'
            f'<div class="pitch">"{escape(entry["ai"].get("said") or entry["line"])}"</div></div>')


def show_contest(c, trip, net):
    """Everything behind one battle: the AI's reply, the signed message and the sum behind each score."""
    for col, e in zip(st.columns(2), c["entries"]):
        with col:
            name, ai = net.name(e["id"]), e["ai"]
            st.html(f"<b style='font-size:1.15rem'>{name}</b> {label(ai)}")
            p = e["parts"]
            st.markdown(f"""**How the score was added up** (fixed code)
- Trust: {e['trust']:g} of 100 × {TRUST_PART} = **{p['Trust']:.1f}**
- Fit: {e['fit']} of 100 × {FIT_PART} = **{p['Fit']:.1f}**. {fit_reason(trip, c['skill'], e['work'])[0].upper() + fit_reason(trip, c['skill'], e['work'])[1:]}.
- Learned: {100 * p['Learned'] / LEARNED_PART:.0f} of 100 × {LEARNED_PART} = **{p['Learned']:.1f}**
- Total: **{e['total']:g}**""")
            if len(ai.get("options", [])) > 1:
                who = "Gemini chose" if ai.get("model") else "The agent took"
                st.markdown(f"**{who} option {ai['choice'] + 1} of {len(ai['options'])}.** The code had already checked all of them:\n" +
                            "\n".join(f"{i + 1}. {text}" for i, text in enumerate(ai["options"])))
            elif ai.get("options"):
                st.markdown("**Only one plan passed the checks,** so there was nothing to choose.")
            if ai.get("note"):
                st.markdown(ai["note"])
            if ai.get("model") and not ai.get("own_line"):
                st.markdown("Gemini's line broke one of our rules, so the agent said a built-in line instead.")
            if ai.get("model"):
                st.markdown(f"**What Gemini replied** ({ai['model']}, {ai['seconds']:.2f} seconds)")
                st.code(ai["reply"], language="json", wrap_lines=True)
                st.markdown("**What it was asked**")
                st.code(ai["prompt"], language=None, wrap_lines=True, height=180)
            letter = e["letter"]
            st.markdown("**The signed message** (real Ed25519 signature)")
            st.code(f"Message number: {letter['message']['number']}\nPublic key: {net.public_key(e['id'])}\nSignature: {letter['signature']}",
                    language=None, wrap_lines=True)


def show_letters(letters):
    """The fake messages from the impersonation attack, with the check anyone can repeat."""
    for x in letters:
        st.markdown(f"**{x['what']}** says it is from {x['claims']}. Result: {x['result']}.")
        st.code(f"Text: {x['message']}\nMessage number: {x['number']}\nSignature: {x['signature']}\n{x['claims']}'s public key: {x['public_key']}",
                language=None, wrap_lines=True)


def fake_it(S):
    """The judge edits a real signed message and sends it through the same check as every other message."""
    net, agents = S.net, S.agents
    attacks.add(net, agents, "tester", "Judge", "The judge", "traveller", islands=())
    if "lab" not in S or S.lab["net"] is not net:       # a fresh letter for each fresh network
        S.lab = {"net": net, "letter": agents["isla"].write("Meet the traveller at Tidal Stage."), "round": S.get("lab_round", 0) + 1, "result": None}
        S.lab_round = S.lab["round"]
    lab = S.lab
    message = lab["letter"]["message"]
    st.markdown("Isla really signed the message below. **Change anything and send it,** or send it untouched, then send it again. "
                "It goes through the same check as every other message in the network.")
    left, right = st.columns([3, 2], gap="large")
    with left:
        text = st.text_input("Message", message["text"], key=f"lab-text-{lab['round']}")
        number = st.number_input("Message number", 1, value=message["number"], key=f"lab-number-{lab['round']}")
        signature = st.text_input("Isla's signature", lab["letter"]["signature"], key=f"lab-sign-{lab['round']}")
        with st.container(horizontal=True):
            if st.button("Send to the network", type="primary"):
                letter = {"message": {**message, "text": text, "number": int(number)}, "signature": signature.strip()}
                changed = [n for n, old, new in [("the text", message["text"], text), ("the number", message["number"], number),
                                                 ("the signature", lab["letter"]["signature"], signature.strip())] if old != new]
                isla = net.profiles["isla"]["trust"]
                ok, why = net.receive(agents["tester"].deliver(letter))
                if net.profiles["tester"]["status"] == "suspended":
                    net.set_status("tester", "active", "This is a test account, so you can keep trying")
                lab["result"] = (ok, why, changed, isla, net.profiles["isla"]["trust"])
                st.rerun()
            if st.button("Get a new signed message"):
                del S["lab"]
                st.rerun()
    with right:
        if lab["result"]:
            ok, why, changed, before, after = lab["result"]
            did = f"You changed {' and '.join(changed)}." if changed else "You changed nothing."
            if ok:
                st.success(f"**Accepted.** {did} The signature matches Isla's key. Now send the same message again.")
            else:
                st.error(f"**Rejected.** {did} Reason: {why}.")
            st.caption(f"Isla's trust: {before:g} → {after:g}. This is in the activity log on the Agents page, under your name, Judge.")
        else:
            st.info("The result appears here.")
        st.caption(f"Isla's public key, which anyone may see: {net.public_key('isla')}")
