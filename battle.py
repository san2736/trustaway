"""The card battles. This file only draws them: the scores come from contest.py and attacks.py.

Everything is timed with CSS delays. 'still' shows the end of the battle without any movement.
"""
from html import escape

from look import AGENT_COLOURS, FACES, PURPLE, TEAL, picture, place_picture

# id: (title on the card, strong colour, special move for the Fit round)
CARDS = {
    "isla": ("The Storyteller", "#E0604A", "Hidden Gem Glow"), "blaze": ("The Thrill Seeker", "#D9481C", "Volcano Blast"),
    "atlas": ("The Navigator", "#0F7C78", "Perfect Timing"), "turbo": ("The Speedster", "#2F6FBF", "Full Throttle"),
    "penny": ("The Bargain Hunter", "#C98A12", "Coin Storm"), "lux": ("The Connoisseur", "#7B4B94", "Golden View"),
    "mirage": ("The Impostor", "#56336B", "False Face"), "hype": ("The Show-off", "#D92E68", "Big Talk"), "slick": ("The Charmer", "#3C3C4C", "Silver Tongue"),
    "network": ("The Guardian", "#0F7C78", ""),
}
FIRST_HIT, ROUND = 1.6, 1.9                 # seconds
LENGTH = FIRST_HIT + 3 * ROUND + 1.2        # how long a whole battle lasts

CSS = """<style>
.stage {border-radius: 24px; padding: 14px 16px 16px; background: radial-gradient(circle at 50% 35%, #FFF3D6, #FFD39A 55%, #F2936B); overflow: hidden; color: #402A3C;}
.stage.dark {background: radial-gradient(circle at 50% 35%, #E9E1F4, #B9A6D3 60%, #7B6199);}
.fighters {display: grid; grid-template-columns: minmax(0, 230px) 70px minmax(0, 230px); justify-content: center; align-items: center; gap: 14px;}
.trio {display: grid; grid-template-columns: repeat(3, minmax(0, 230px)); justify-content: center; gap: 16px;}
.fcard {border-radius: 20px; padding: 9px; background: var(--c); box-shadow: 0 10px 24px #402A3C44;}
.fcard > div {background: #FFFDF8; border-radius: 13px; padding: 10px 12px 12px;}
.fcard .top {display: flex; justify-content: space-between; align-items: center; font-weight: 800; font-size: 1.15rem;}
.fcard .art {border-radius: 10px; margin: 7px 0; text-align: center; background: repeating-conic-gradient(from 0deg, var(--l) 0 12deg, #fff 12deg 24deg);}
.fcard .title {font-size: .84rem; font-weight: 700; color: var(--c); text-align: center;}
.hp {height: 15px; border-radius: 99px; background: #E9DDD0; overflow: hidden; display: flex; margin-top: 7px;}
.hp i {display: block; height: 100%; flex: none;}
.versus {width: 70px; height: 70px; line-height: 70px; border-radius: 50%; background: #402A3C; color: #fff; text-align: center; font-weight: 800; font-size: 1.6rem;}
.proposals {display: grid; grid-template-columns: 1fr 1fr; gap: 14px; max-width: 860px; margin: 12px auto 0;}
.proposal {background: #FFFDF8; border-radius: 14px; padding: 8px 13px;} .proposal .pitch {margin: 5px 0 0; font-size: .92rem;}
.calls {position: relative; height: 50px; margin-top: 12px;}
.call {position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; opacity: 0;}
.call span {background: #402A3C; color: #fff; border-radius: 14px; padding: 9px 20px; font-size: 1.05rem; text-align: center;}
.call b {color: #FFD986; white-space: nowrap;}
.end {text-align: center; font-size: 1.3rem; font-weight: 800; background: #fff; border-radius: 14px; padding: 8px; }
.dark .fcard .title, .dark .fcard .art {display: none;} .dark .fighters {grid-template-columns: minmax(0, 230px) 44px minmax(0, 230px);} .dark .versus {width: 44px; height: 44px; line-height: 44px; font-size: 1rem;}
.dark .fcard {padding: 6px;} .dark .fcard > div {padding: 7px 12px;} .dark .mini {display: inline-block;} .mini {display: none; margin-right: 9px; vertical-align: middle;}
.dark .move {margin-top: 6px; padding: 6px 16px;} .dark .seal {font-size: .95rem; padding: 2px 0;}
.say {background: #fff; border-radius: 14px; padding: 9px 13px; margin-top: 10px; min-height: 56px;}
.ballot {text-align: center; font-weight: 800; border: 3px solid; border-radius: 10px; margin: 10px auto 0; width: 110px; transform: rotate(-5deg); background: #fff;}

@keyframes in-isla {from {opacity: 0; transform: translateY(-120px) rotate(-14deg);} 60% {transform: translateY(12px) rotate(4deg);}}
@keyframes in-blaze {from {opacity: 0; transform: scale(.1);} 55% {transform: scale(1.22) rotate(5deg);} 75% {transform: scale(.94) rotate(-4deg);}}
@keyframes in-atlas {from {opacity: 0; transform: translateX(-160px);}}
@keyframes in-turbo {from {opacity: 0; transform: translateX(700px) skewX(-30deg);} 65% {transform: translateX(-34px) skewX(14deg);}}
@keyframes in-penny {from {opacity: 0; transform: perspective(700px) rotateY(720deg) scale(.4);}}
@keyframes in-lux {from {opacity: 0; transform: translateY(70px); filter: brightness(2.4);} 60% {filter: brightness(1.5);}}
@keyframes in-mirage {0% {opacity: 0; transform: translateX(-30px);} 25% {opacity: .8; transform: translateX(24px);} 40% {opacity: .1;} 60% {opacity: .9; transform: translateX(-12px);} 75% {opacity: .2;}}
@keyframes in-hype {from {opacity: 0; transform: translateY(-260px);} 50% {transform: translateY(0) scale(1.08, .88);} 70% {transform: translateY(-46px);} 85% {transform: translateY(0) scale(1.04, .94);}}
@keyframes in-slick {from {opacity: 0; transform: translateX(-260px) rotate(-24deg);} 70% {transform: translateX(16px) rotate(5deg);}}
@keyframes in-network {from {opacity: 0; transform: scale(1.7);}}
@keyframes lunge-left {45% {transform: translateX(-70px) rotate(-7deg);}}
@keyframes lunge-right {45% {transform: translateX(70px) rotate(7deg);}}
@keyframes shake {20% {transform: translateX(-9px);} 40% {transform: translateX(9px); filter: brightness(1.5) saturate(1.6);} 60% {transform: translateX(-6px);} 80% {transform: translateX(6px);}}
@keyframes grow {from {width: 0;}}
@keyframes call {0% {opacity: 0; transform: scale(.6);} 12%, 84% {opacity: 1; transform: none;} 100% {opacity: 0;}}
@keyframes faint {to {transform: rotate(7deg) translateY(16px); filter: grayscale(.85) opacity(.65);}}
@keyframes cheer {50% {transform: scale(1.07);}}
@keyframes pop {from {opacity: 0; transform: scale(.5);}}
.still * {animation: none !important;} .still .calls .call {display: none !important;} .still .calls {height: auto;}
.still .fainted {transform: rotate(4deg) translateY(8px); filter: grayscale(.85) opacity(.65);}
@media (prefers-reduced-motion: reduce) {.stage * {animation: none !important;} .stage .call {display: none !important;} .fainted {filter: grayscale(.85) opacity(.65);}}
@media (min-width: 1500px) {.fighters {grid-template-columns: minmax(0, 300px) 90px minmax(0, 300px);} .fcard .art img {width: 128px !important; height: 128px !important;} .trio {grid-template-columns: repeat(3, minmax(0, 290px));}}
@media (max-width: 900px) and (min-width: 641px) {.fighters {grid-template-columns: minmax(0, 210px) 56px minmax(0, 210px);} .versus {width: 56px; height: 56px; line-height: 56px; font-size: 1.2rem;}}
@media (max-width: 640px) {
.dark .fighters {grid-template-columns: 1fr 34px 1fr; gap: 6px;} .dark .versus {width: 34px; height: 34px; line-height: 34px; font-size: .85rem;}
.dark .fcard > div {padding: 6px 7px;} .dark .fcard .top {font-size: .88rem; white-space: nowrap;} .dark .mini {margin-right: 5px;} .dark .mini img {width: 28px !important; height: 28px !important;}
.stage {padding: 14px 8px 16px;} .fighters {grid-template-columns: 1fr 38px 1fr; gap: 5px;} .versus {width: 38px; height: 38px; line-height: 38px; font-size: .95rem;}
.fcard {padding: 5px; border-radius: 14px;} .fcard > div {padding: 7px;} .fcard .top {font-size: .98rem;} .fcard .title {font-size: .72rem;}
.fcard .art img {width: 92px !important; height: 92px !important;} .call span {font-size: .9rem; padding: 7px 12px;} .end {font-size: 1.1rem;}
.proposals {gap: 6px;} .proposal {padding: 7px 8px; font-size: .84rem;} .proposal .pitch {font-size: .84rem;} .trio {gap: 6px;} .trio .art img {width: 74px !important; height: 74px !important;} .say {font-size: .8rem; padding: 7px; min-height: 120px;} .ballot {width: auto; font-size: .9rem;}
}
</style>"""


def card(id, name, corner="", hp="", moves="", fainted="", enter=0):
    """One agent card. enter is the delay before it arrives, in its own style. moves is its CSS animation in the fight."""
    title, colour, _ = CARDS[id]
    face = picture(f'<svg viewBox="0 0 100 100">{FACES[id]}</svg>', id, "width:96px;height:96px")
    small = picture(f'<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="49" fill="{AGENT_COLOURS[id]}"/>{FACES[id]}</svg>', id, "width:44px;height:44px;vertical-align:middle")
    return (f'<div style="animation: in-{id} 1s {enter}s both"><div style="animation: {moves or "none"}"><div class="{"fainted" if fainted else ""}" style="animation: {fainted or "none"}">'
            f'<div class="fcard" style="--c:{colour};--l:{AGENT_COLOURS[id]}"><div><div class="top"><span><span class="mini">{small}</span>{escape(name)}</span><span>{corner}</span></div>'
            f'<div class="art">{face}</div><div class="title">{title}</div>{hp}</div></div></div></div></div>')


def power(parts):
    """A bar that grows by the points scored in each round. At the end its length is the agent's score out of 100."""
    colours = {"Trust": TEAL, "Fit": "#D9861A", "Learned": PURPLE}
    pieces = "".join(f'<i style="width:{points:.1f}%;background:{colours[part]};animation: grow .5s {FIRST_HIT + i * ROUND + .2:.2f}s both"></i>'
                     for i, (part, points) in enumerate(parts.items()))
    return f'<div class="hp">{pieces}</div>'


def rival_battle(entries, names, still=False, under=None, tie=""):
    """Three rounds: Trust, Fit and Learned. Each agent scores its real points, so the higher total always wins."""
    left, right = entries if entries[0]["id"] in ("isla", "atlas", "penny") else entries[::-1]      # same sides every time
    winner = entries[0]
    out = f'<div class="stage {"still" if still else ""}"><div class="fighters">'
    for me, other, way in [(left, right, "right"), (right, left, "left")]:
        moves = ", ".join([f"lunge-{way} .5s {FIRST_HIT + i * ROUND + (0 if way == 'right' else .35):.2f}s" for i in range(3)]
                          + [f"shake .5s {FIRST_HIT + i * ROUND + .6:.2f}s" for i in range(3)]
                          + ([f"cheer .6s {LENGTH - 1:.2f}s 2"] if me is winner else []))
        out += card(me["id"], names[me["id"]], f'<span style="animation: pop .4s {LENGTH - .8:.2f}s both">{me["total"]:g}</span>', power(me["parts"]), moves,
                    "" if me is winner else f"faint .6s {LENGTH - 1.2:.2f}s forwards", 0 if way == "right" else .4)
        if way == "right":
            out += '<div class="versus" style="animation: pop .4s .9s both">VS</div>'
    out += "</div>"
    if under:       # what each agent proposed, shown the whole time
        out += f'<div class="proposals">{under[left["id"]]}{under[right["id"]]}</div>'
    out += '<div class="calls">'
    for i, part in enumerate(["Trust", "Fit", "Learned"]):
        moves = [{"Trust": "Proven Record", "Fit": CARDS[e["id"]][2], "Learned": "Crowd Memory"}[part] for e in (left, right)]
        words = " vs ".join(dict.fromkeys(moves))
        if part == "Learned" and left["parts"][part] == right["parts"][part]:
            words = "level, as neither has a head start"
        out += (f'<div class="call" style="animation: call {ROUND}s {FIRST_HIT + i * ROUND - .3}s"><span>Round {i + 1}, {part}: {words} '
                f'<b>{left["parts"][part]:.0f} : {right["parts"][part]:.0f}</b></span></div>')
    out += f'<div class="end" style="animation: pop .5s {LENGTH - .8}s both">{tie or names[winner["id"]] + ' wins!'}</div></div></div>'
    return out


def team_battle(vote, place, names, still=False):
    """The three hired agents argue about one place. Each speaks, then votes."""
    keep = vote["keep"]
    out = (f'<div class="stage {"still" if still else ""}"><div style="display:flex;justify-content:center;align-items:center;gap:14px;margin-bottom:12px">'
           f'{place_picture(place["id"], "width:120px;border-radius:10px;border:3px solid #fff")}<b style="font-size:1.2rem">Is {place["name"]} worth {place["price"]:,} shells?</b></div><div class="trio">')
    for i, (who, yes, line) in enumerate(vote["votes"]):
        at = 1 + i * 2
        colour, word = ("#0A5E5A", "KEEP") if yes else ("#B3261E", "CUT")
        source = '<span class="tag good">Live Gemini</span>' if who in vote["ai"].get("written_by_ai", []) else '<span class="tag info">Built-in line</span>'
        out += (f'<div>{card(who, names[who], enter=i * .4)}<div class="say" style="animation: pop .4s {at + .6}s both">{source}<br>"{escape(line)}"</div>'
                f'<div class="ballot" style="color:{colour};animation: pop .3s {at + 1.7}s both">{word}</div></div>')
    yes = sum(v[1] for v in vote["votes"])
    return out + (f'</div><div class="end" style="margin-top:16px;animation: pop .5s 7.4s both">{max(yes, 3 - yes)} to {min(yes, 3 - yes)}: '
                  f'the team {"keeps" if yes >= 2 else "cuts"} it</div></div>')


TEAM_LENGTH = 8.2


def attack_ring(bad, name, title):
    """The top of an attack fight: the attacker's card against the network's card."""
    return (f'<div class="fighters">{card(bad, name)}<div class="versus" style="animation: pop .4s .9s both">VS</div>'
            f'{card("network", "The network", enter=.4)}</div>')
