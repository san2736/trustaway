"""How things look: colours, avatars, the map and small HTML pieces. No logic here."""
from base64 import b64encode
from html import escape

from drawings import draw
from festara import CROWDED, ISLANDS, PLACES, REVIEWS, clock, rating
from trip import comfort, crowded_stops, stops_per_day

CORAL, TEAL, GOLD, INK, RED, PURPLE = "#EC5B45", "#0F7C78", "#F5B63F", "#402A3C", "#B3261E", "#6A3D85"
AGENT_COLOURS = {"blaze": "#FFD0A1", "turbo": "#BFD9F7", "lux": "#E6D0EE", "shelly": "#BFE6D3", "network": "#E2F3EA", "isla": "#FFC9B8", "penny": "#FFE29A", "atlas": "#A9DDD6",
                 "mirage": "#D9C8E8", "hype": "#FFB3C7", "slick": "#C9CEDA"}
ISLAND_COLOURS = {"melodia": "#EC5B45", "saveura": "#E39A1C", "luminara": "#7B4B94", "velocita": "#0F7C78"}
ISLAND_SPOTS = {"melodia": (165, 105), "saveura": (300, 235), "luminara": (440, 90), "velocita": (580, 215)}

CSS = f"""<style>
.block-container {{max-width: min(1500px, 94vw); padding-top: 4.2rem;}}
.hero {{background: linear-gradient(100deg, {CORAL}, #F28A4B 55%, {GOLD}); border-radius: 16px; padding: 8px 20px; color: {INK}; display: flex; align-items: baseline; gap: 16px; flex-wrap: wrap;}}
.hero h1 {{color: {INK}; font-size: 1.6rem; margin: 0; padding: 0; line-height: 1.1;}}
.hero p {{margin: 0; font-size: .95rem; font-weight: 600;}}
.card {{background: #fff; border: 1px solid #F0DDC8; border-radius: 16px; padding: 16px 18px; margin-bottom: 10px; color: {INK};}}
.row {{display: flex; gap: 14px; align-items: flex-start;}}
.row > div {{flex: 1; min-width: 0;}}
.row img {{flex: none;}}
[data-testid="stButtonGroup"] > div {{flex-wrap: wrap !important;}}
.small {{font-size: .88rem; color: #6B5566;}}
.bubble {{background: #fff; border: 1px solid #F0DDC8; border-radius: 4px 16px 16px 16px; padding: 10px 14px; margin-bottom: 10px;}}
.bubble.bad {{border: 2px solid {RED}; background: #FFF1EF;}}
.tag {{display: inline-block; border-radius: 99px; padding: 2px 10px; font-size: .8rem; font-weight: 700; margin: 2px 4px 2px 0;}}
.good {{background: #DDF1EC; color: #0A5E5A;}} .bad-tag {{background: #FBDDD8; color: #8E1B14;}}
.info {{background: #FBEBD5; color: #6B4A12;}} .human {{background: #E9DDF2; color: #56336B;}}
.bar {{background: #F4E6D6; border-radius: 99px; height: 12px; overflow: hidden; margin: 4px 0;}}
.bar i {{display: block; height: 100%; border-radius: 99px;}}
.review {{border-top: 1px dashed #F0DDC8; margin-top: 8px; padding-top: 7px; font-size: .92rem;}}
.finder {{margin: 0 0 10px;}} .chips {{display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px;}}
.found {{display: flex; gap: 8px; align-items: center; background: #fff; border: 1px solid #F0DDC8; border-radius: 12px; padding: 3px 10px 3px 5px; font-size: .84rem; opacity: .75;}}
.found.in {{border: 2px solid {TEAL}; opacity: 1;}}
.banner {{background: #FBDDD8; border: 2px solid {RED}; border-radius: 14px; padding: 9px 16px; color: {INK};}}
.reply {{display: flex; gap: 9px; align-items: center; margin: 8px 0 0 26px; padding-left: 12px; border-left: 3px solid #F0DDC8; font-size: .94rem;}}
.reply img {{flex: none;}}
.isle {{display: grid; grid-template-columns: 86px 1fr 38px; gap: 8px; align-items: center; font-size: .86rem;}}
.isle b {{text-align: right;}} .isle .bar {{height: 8px;}}
.proof {{display: grid; grid-template-columns: 118px 1fr; gap: 10px; align-items: center; margin-top: 12px;}}
.proof > div {{display: flex; align-items: center; gap: 8px;}} .proof i {{height: 22px; border-radius: 0 4px 4px 0;}}
.rival {{min-height: 100%;}} .rival.best {{border: 3px solid {TEAL};}}
.parts {{display: flex; height: 14px; background: #F4E6D6; border-radius: 99px; overflow: hidden; margin: 12px 0 6px; gap: 2px;}} .parts i {{height: 100%;}}
.keys {{display: flex; gap: 14px; flex-wrap: wrap;}} .key {{display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px;}}
.pitch {{margin: 12px 0; font-size: 1.05rem;}}
.four {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin: 5px 0 6px;}}
.totals {{display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;}}
.totals > div {{background: #fff; border: 1px solid #F0DDC8; border-radius: 14px; padding: 10px 14px;}}
.totals b {{font-size: 1.45rem;}}
.stop {{display: flex; gap: 12px; padding: 6px 0; border-top: 1px dashed #F0DDC8;}}
.visit {{padding: 8px 0; border-top: 1px dashed #F0DDC8;}}
.when {{color: {TEAL}; font-weight: 700; font-size: .9rem;}}
.log {{display: grid; grid-template-columns: 100px 120px 1fr; gap: 10px; padding: 8px 4px; border-bottom: 1px solid #F3E4D3;}}
.shelly {{display: flex; gap: 16px; align-items: center; background: #E2F3EA; border-radius: 18px; padding: 7px 18px 7px 10px;}}
.shelly img, .side img {{flex: none;}}
.shelly .name {{color: #0A5E5A; font-weight: 800;}}
.path {{display: flex; gap: 8px; flex-wrap: wrap; margin: 4px 0;}}
.path span {{flex: 1; min-width: 110px; text-align: center; padding: 7px 8px; border-radius: 99px; background: #F7E6D3; font-weight: 700; font-size: .9rem;}}
.path .past {{background: #DDF1EC; color: #0A5E5A;}}
.path .now {{background: {INK}; color: #fff;}}
.move {{display: grid; grid-template-columns: 1fr 130px 150px; gap: 16px; align-items: center; background: #fff; border-radius: 16px; padding: 12px 18px; margin-top: 10px;}}
.seal {{text-align: center; font-weight: 800; font-size: 1.12rem; border: 3px solid; border-radius: 10px; padding: 4px 0; transform: rotate(-5deg);}}
.appear {{animation: appear .45s both;}}
.slam {{animation: slam .35s both;}}
.drain {{animation: drain .9s both;}}
@keyframes appear {{from {{opacity: 0; transform: translateY(12px);}}}}
@keyframes slam {{from {{opacity: 0; transform: rotate(-5deg) scale(2.2);}}}}
@keyframes drain {{from {{width: var(--from);}}}}
@media (prefers-reduced-motion: reduce) {{.appear, .slam, .drain {{animation: none;}}}}
@media (min-width: 1800px) {{[data-testid="stMainBlockContainer"] {{zoom: 1.18;}}}}
@media (min-width: 2400px) {{[data-testid="stMainBlockContainer"] {{zoom: 1.5;}}}}
@media (max-width: 900px) {{[data-testid="stMain"] button p {{font-size: .88rem; white-space: nowrap;}} [data-testid="stMain"] button {{padding-left: .6rem; padding-right: .6rem;}}}}
@media (max-width: 430px) {{[data-testid="stButtonGroup"] button {{padding: 0 .45rem;}} [data-testid="stButtonGroup"] button p {{font-size: .82rem;}} [data-testid="stMain"] button p {{white-space: normal;}}}}
@media (max-width: 640px) {{
.block-container {{padding: 4rem .8rem 2rem;}}
.hero {{padding: 10px 18px; border-radius: 16px;}} .hero h1 {{font-size: 1.6rem;}} .hero p {{font-size: .88rem;}}
.shelly {{padding: 10px 12px; gap: 10px; align-items: flex-start;}} .shelly img {{width: 54px !important; height: 54px !important;}}
.path {{gap: 5px; flex-wrap: nowrap;}} .path span {{min-width: 0; flex: 1; font-size: 0; padding: 4px;}}
.path .now {{flex: none; font-size: .88rem; padding: 6px 14px;}}
.move {{grid-template-columns: 1fr 1fr; padding: 12px 14px;}} .move > div:first-child {{grid-column: 1 / -1;}} .seal {{font-size: 1rem;}}
.totals {{grid-template-columns: 1fr 1fr;}}
.visit {{overflow: hidden;}} .visit img {{float: left; width: 108px !important; margin: 5px 12px 2px 0 !important;}}
.log {{grid-template-columns: 1fr; gap: 2px;}}
}}
</style>"""

EYES = '<circle cx="39" cy="50" r="3.4" fill="#402A3C"/><circle cx="61" cy="50" r="3.4" fill="#402A3C"/>'
SMILE = '<path d="M40 62 Q50 71 60 62" fill="none" stroke="#402A3C" stroke-width="3" stroke-linecap="round"/>'
FACE = '<circle cx="50" cy="53" r="25" fill="{}"/>'
FACES = {
    "blaze": '<path d="M24 48 Q18 26 32 26 Q28 12 44 16 Q50 2 58 15 Q74 10 70 26 Q84 28 76 48Z" fill="#E2502F"/><path d="M36 34 Q34 24 44 26 Q50 14 57 25 Q66 22 64 34Z" fill="#F5B63F"/>'
             + FACE.format("#D9966B") + EYES + '<path d="M38 60 Q50 76 62 60Z" fill="#fff" stroke="#402A3C" stroke-width="2.5" stroke-linejoin="round"/>',
    "turbo": FACE.format("#F1C7A3") + '<path d="M25 44 Q26 20 50 20 Q74 20 75 44Z" fill="#2F6FBF"/><path d="M46 20 h8 v22 h-8Z" fill="#fff"/><rect x="24" y="42" width="52" height="16" rx="8" fill="#402A3C"/>'
             '<circle cx="39" cy="50" r="6.5" fill="#BFE6F7"/><circle cx="61" cy="50" r="6.5" fill="#BFE6F7"/>' + SMILE,
    "lux": '<path d="M22 76 Q18 22 50 22 Q82 22 78 76 L68 76 L68 44 L32 44 L32 76Z" fill="#2C2233"/>' + FACE.format("#B9794F").replace('r="25"', 'r="22"') + '<path d="M28 44 Q32 26 50 27 Q70 27 72 46 Q56 42 48 33 Q42 43 28 44Z" fill="#2C2233"/>'
           + EYES + '<path d="M42 63 Q50 69 58 63" fill="none" stroke="#A5283F" stroke-width="4" stroke-linecap="round"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="3.4" fill="#fff"/>' for x, y in [(34, 78), (42, 82), (50, 84), (58, 82), (66, 78)]),
    "shelly": '<ellipse cx="42" cy="62" rx="31" ry="24" fill="#0F7C78"/><path d="M42 40 L54 50 L50 66 L34 66 L30 50Z" fill="#7CC6A6"/>'
              '<ellipse cx="42" cy="80" rx="33" ry="6" fill="#F7E3B5"/><ellipse cx="24" cy="86" rx="9" ry="5" fill="#8CCB8A"/><ellipse cx="58" cy="86" rx="9" ry="5" fill="#8CCB8A"/>'
              '<path d="M64 76 Q70 62 68 50 L84 50 Q86 72 72 80Z" fill="#8CCB8A"/><circle cx="76" cy="42" r="15" fill="#8CCB8A"/>'
              '<circle cx="71" cy="40" r="3" fill="#402A3C"/><circle cx="83" cy="40" r="3" fill="#402A3C"/><path d="M71 48 Q77 54 83 48" fill="none" stroke="#402A3C" stroke-width="2.6" stroke-linecap="round"/>'
              '<ellipse cx="76" cy="29" rx="17" ry="4" fill="#F5B63F"/><path d="M67 29 Q68 18 76 18 Q84 18 85 29Z" fill="#F5B63F"/>',
    "network": '<path d="M50 14 L80 25 V48 Q80 74 50 88 Q20 74 20 48 V25Z" fill="#0F7C78"/><path d="M36 50 L47 61 L66 39" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>',
    "isla": '<path d="M26 36 Q14 60 19 80 Q27 86 34 78 L34 36Z M74 36 Q86 60 81 80 Q73 86 66 78 L66 36Z" fill="#6B3A2E"/>' + FACE.format("#E3A47C") + EYES + SMILE
            + '<ellipse cx="50" cy="34" rx="36" ry="7" fill="#F5B63F"/><path d="M31 33 Q33 13 50 13 Q67 13 69 33Z" fill="#F5B63F"/>'
              '<circle cx="66" cy="29" r="6" fill="#EC5B45"/><circle cx="66" cy="29" r="2" fill="#fff"/>',
    "penny": '<circle cx="50" cy="20" r="11" fill="#3A2430"/><circle cx="50" cy="48" r="27" fill="#3A2430"/>' + FACE.format("#C98A62").replace('r="25"', 'r="23"')
             + EYES + SMILE + '<circle cx="25" cy="64" r="5.5" fill="#E39A1C"/><circle cx="75" cy="64" r="5.5" fill="#E39A1C"/>',
    "atlas": FACE.format("#F1C7A3") + EYES + '<path d="M43 65 L57 65" stroke="#402A3C" stroke-width="3" stroke-linecap="round"/>'
             + '<g fill="none" stroke="#402A3C" stroke-width="2.5"><circle cx="39" cy="50" r="8"/><circle cx="61" cy="50" r="8"/><path d="M47 50 L53 50"/></g>'
               '<path d="M25 39 Q28 20 50 20 Q72 20 75 39Z" fill="#0F7C78"/><rect x="22" y="36" width="56" height="6" rx="3" fill="#0A5E5A"/>',
    "mirage": FACE.format("#E9DDF2") + '<path d="M24 44 Q50 34 76 44 Q76 60 62 59 Q54 58 50 53 Q46 58 38 59 Q24 60 24 44Z" fill="#56336B"/>'
              '<circle cx="39" cy="50" r="3.4" fill="#fff"/><circle cx="61" cy="50" r="3.4" fill="#fff"/>'
              '<path d="M42 68 Q52 73 60 65" fill="none" stroke="#402A3C" stroke-width="3" stroke-linecap="round"/>'
              '<ellipse cx="50" cy="34" rx="36" ry="7" fill="#F5B63F" opacity=".45"/><path d="M31 33 Q33 13 50 13 Q67 13 69 33Z" fill="#F5B63F" opacity=".45"/>',
    "hype": '<path d="M26 44 L22 20 L36 30 L42 12 L52 28 L64 12 L67 30 L80 21 L74 46Z" fill="#D92E68"/>' + FACE.format("#F1C7A3") + EYES
            + '<ellipse cx="50" cy="66" rx="9" ry="7" fill="#402A3C"/><path d="M80 60 l3 6 7 1 -5 5 1 7 -6 -3 -6 3 1 -7 -5 -5 7 -1Z" fill="#E39A1C"/>',
    "slick": FACE.format("#D9A47E") + '<path d="M25 46 Q22 18 54 19 Q80 21 75 44 Q62 30 25 46Z" fill="#2C2C38"/>'
             '<rect x="29" y="44" width="18" height="11" rx="4" fill="#2C2C38"/><rect x="53" y="44" width="18" height="11" rx="4" fill="#2C2C38"/><path d="M46 47 L54 47" stroke="#2C2C38" stroke-width="3"/>'
             '<path d="M42 65 Q55 71 61 61" fill="none" stroke="#402A3C" stroke-width="3" stroke-linecap="round"/>',
}


def picture(svg, alt, style):
    """Streamlit removes raw SVG from pages, so each drawing is shown as an image."""
    code = b64encode(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).encode()).decode()
    return f'<img alt="{escape(alt)}" style="{style}" src="data:image/svg+xml;base64,{code}">'


def avatar(id, size=64):
    svg = ('<svg viewBox="0 0 100 100">'
            f'<circle cx="50" cy="50" r="49" fill="{AGENT_COLOURS.get(id, "#F4E6D6")}"/>{FACES.get(id, FACE.format("#E3A47C") + EYES + SMILE)}</svg>')
    return picture(svg, id, f"width:{size}px;height:{size}px")


def place_picture(id, style="width:100%;border-radius:12px;display:block"):
    return picture(draw(PLACES[id]), f"Drawing of {PLACES[id]['name']}", style)


def star_text(stars):
    return f'<span style="color:#8A5A00;font-weight:700">★ {stars:.1f}</span>'


def place_card(p, mine):
    """Drawing, facts and reviews. mine holds reviews written in this app."""
    shut = p["closed_day"] == "all"
    price = f'{p["price"]:,} shells' if p["price"] else "Free"
    hours = f'{clock(p["opens"])} to {clock(p["closes"])}'
    if not shut and p["closed_day"]:
        hours += f', closed {p["closed_day"]}'
    gem = ' <span class="tag info">hidden gem</span>' if p["gem"] else ""
    reviews = "".join(f'<div class="review"><b>{escape(name)}</b> {"★" * stars}{tag}<br>{escape(words)}</div>'
                      for name, stars, words, tag in [(*r, ' <span class="tag good">visited</span>') for r in mine]
                      + [(*r, "") for r in REVIEWS.get(p["id"], [])])
    top = '<span class="tag bad-tag">shut for repairs</span>' if shut else star_text(rating(p["id"], mine))
    return (f'<div class="card">{place_picture(p["id"])}<div style="margin-top:10px"><b style="font-size:1.12rem">{p["name"]}</b>{gem}</div>'
            f'<div>{top} <span class="small">{p["interest"]} · {price}<br>{hours}</span></div>{reviews}</div>')


def totals(cost):
    return '<div class="totals">' + "".join(f'<div><span class="small">{label}</span><br><b>{cost[key]:,}</b> shells</div>' for label, key in
                                            [("Total", "total"), ("Stays", "stays"), ("Places", "places"), ("Boats", "boats")]) + "</div>"


def bar(value, colour=None):
    colour = colour or (TEAL if value >= 45 else GOLD if value >= 30 else RED)
    return f'<div class="bar"><i style="width:{value}%;background:{colour}"></i></div>'


def agent_card(p, status_text, vouchers):
    kind = {"active": "good", "stopped": "human"}.get(p["status"], "bad-tag")
    stamped = {s["island"] for s in p["stamps"]}
    islands = "".join(f'<div class="isle"><span>{ISLANDS[i]["name"]}{" ✓" if i in stamped else ""}</span>'
                      f'<div>{bar(score, ISLAND_COLOURS[i])}</div><b>{score:g}</b></div>' for i, score in p["local"].items())
    vouched = f"<b>Vouched for by:</b> {', '.join(vouchers)}" if vouchers else "<b>Vouched for by:</b> nobody yet"
    allowed = ", ".join(p["allowed"])
    return f"""<div class="card"><div class="row">{avatar(p["id"], 76)}<div>
        <b style="font-size:1.2rem">{p["name"]}</b> <span class="tag {kind}">{status_text}</span>
        <div class="small">{p["skill"].capitalize()} · owned by {p["owner"]}</div></div></div>
        <p style="margin:10px 0 6px">{p["about"]}</p>
        <div><b>Trust {p["trust"]:g}</b>/100{bar(p["trust"])}</div>
        <div class="small"><b>Allowed to:</b> {allowed}. Nothing else.</div>
        <div class="small">{vouched}</div>
        <div class="small" style="margin-top:8px"><b>Trust on each island</b> (✓ = passport stamp)</div>{islands}</div>"""


def shortlist(rows, name):
    """Who was found for a job, and why each one is or is not on the shortlist."""
    chosen = sum(r["in"] for r in rows)
    chips = "".join(f'<div class="found {"in" if r["in"] else ""}">{avatar(r["id"], 24)}<span><b>{name(r["id"])}</b> {r["why"]}</span></div>' for r in rows)
    return f'<div class="finder"><b>{len(rows)} agents found, {chosen} shortlisted by trust on your islands</b><div class="chips">{chips}</div></div>'


def change_box(changes):
    return ('<div class="card" style="border:2px solid #F5B63F"><b>What changed</b>' + "".join(f"<br>{escape(c)}" for c in changes) + "</div>") if changes else ""


def bubble(chat, name):
    if chat["who"] == "storm":
        return f'<div class="card" style="background:#FFE9BF;border-color:{GOLD}"><b>Storm warning:</b> {escape(chat["text"])}</div>'
    bad = "" if chat["ok"] else f'<div style="color:{RED};margin-top:6px"><b>Rejected:</b> {escape("; ".join(chat["problems"]))}</div>'
    tag = '<span class="tag info">replaced by a newer message</span>' if chat.get("old") else '<span class="tag good">signed and checked</span>' if chat["ok"] else '<span class="tag bad-tag">failed the check</span>'
    return (f'<div class="row">{avatar(chat["who"], 52)}<div class="bubble {"" if chat["ok"] else "bad"}">'
            f'<b>{name}</b> {tag}<br>{escape(chat["text"])}{bad}</div></div>')


def island_map(route=None, cancelled=()):
    """Festara as a drawing. Visited islands are linked in order."""
    order = list(dict.fromkeys(d["island"] for d in route)) if route else []
    parts = ['<svg viewBox="0 0 740 320" font-family="Nunito, Verdana, sans-serif">',
             '<rect width="740" height="320" fill="#BFE6E1"/>']
    for x, y in [(60, 50), (250, 60), (90, 250), (420, 270), (650, 70), (520, 40), (680, 290)]:
        parts.append(f'<path d="M{x} {y} q8 -7 16 0 t16 0" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>')
    for a, b in zip(order, order[1:]):
        (x1, y1), (x2, y2) = ISLAND_SPOTS[a], ISLAND_SPOTS[b]
        parts.append(f'<path d="M{x1} {y1} Q{(x1 + x2) / 2} {min(y1, y2) - 30} {x2} {y2}" fill="none" stroke="{INK}" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round"/>')
    for a, b in cancelled:
        (x1, y1), (x2, y2) = ISLAND_SPOTS[a], ISLAND_SPOTS[b]
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        parts.append(f'<path d="M{x-10} {y-10} L{x+10} {y+10} M{x+10} {y-10} L{x-10} {y+10}" stroke="{RED}" stroke-width="6" stroke-linecap="round"/>')
    icons = {"melodia": '<path d="M-6 8 V-12 L10 -16 V4" fill="none" stroke="#fff" stroke-width="4"/><circle cx="-10" cy="8" r="5" fill="#fff"/><circle cx="6" cy="4" r="5" fill="#fff"/>',
             "saveura": '<path d="M-14 -2 H14 Q12 12 0 12 Q-12 12 -14 -2Z" fill="#fff"/><path d="M-6 -7 q4 -4 0 -9 M5 -7 q4 -4 0 -9" fill="none" stroke="#fff" stroke-width="3"/>',
             "luminara": '<rect x="-9" y="-11" width="18" height="22" rx="7" fill="#fff"/><path d="M0 -17 V-11 M0 11 V18" stroke="#fff" stroke-width="3"/><circle r="4" fill="#F5B63F"/>',
             "velocita": '<path d="M-18 12 L-5 -12 H5 L18 12Z" fill="#fff"/><path d="M-5 -12 L0 -4 L5 -12Z" fill="#EC5B45"/>'}
    for id, (x, y) in ISLAND_SPOTS.items():
        faded = 0.45 if order and id not in order else 1
        number = f'<circle cx="46" cy="-28" r="14" fill="{INK}"/><text x="46" y="-23" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">{order.index(id) + 1}</text>' if id in order else ""
        parts.append(f'<g transform="translate({x} {y})" opacity="{faded}"><ellipse rx="64" ry="40" cy="6" fill="#F7E3B5"/>'
                     f'<ellipse rx="52" ry="31" fill="{ISLAND_COLOURS[id]}"/>{icons[id]}{number}'
                     f'<text y="66" text-anchor="middle" font-size="17" font-weight="700" fill="{INK}">{ISLANDS[id]["name"]}</text></g>')
    return picture("".join(parts) + "</svg>", "Map of Festara", "width:100%;border-radius:16px;display:block")


def day_card(number, day, stay):
    colour = ISLAND_COLOURS[day["island"]]
    lines = ""
    if day["boat"]:
        boat = day["boat"]
        lines += (f'<div class="visit"><span class="when">9:00 AM</span><br>{boat["name"].capitalize()}'
                  f'<div class="small">{boat["hours"]:g} h · {boat["price"]} shells</div></div>')
    for s in day["stops"]:
        p = PLACES[s["place"]]
        gem = '<span class="tag info">hidden gem</span>' if p["gem"] else ""
        price = f'{p["price"]:,} shells' if p["price"] else "free"
        lines += (f'<div class="visit"><span class="when">{clock(s["start"])} – {clock(s["end"])}</span><br>'
                  f'{place_picture(p["id"], "width:100%;max-width:300px;border-radius:10px;display:block;margin:5px 0")}'
                  f'<b>{p["name"]}</b> {star_text(rating(p["id"]))}<div class="small">{p["interest"]} · {price}</div>{gem}</div>')
    if not day["stops"]:
        lines += '<div class="stop small">A free day to wander.</div>'
    return (f'<div class="card" style="border-top:6px solid {colour}"><b>Day {number} · {day["day"]} · {ISLANDS[day["island"]]["name"]}</b>'
            f'{lines}<div class="stop small">Night at {stay}</div></div>')


def log_rows(entries, zone):
    names = {"good": "good", "bad": "bad-tag", "human": "human", "info": "info"}
    return "".join(f'<div class="log"><span class="small">{e["time"].astimezone(zone).isoformat(sep=" ", timespec="milliseconds")[11:23]}</span><b>{escape(e["who"])}</b>'
                   f'<div><span class="tag {names[e["kind"]]}">{escape(e["action"])}</span><br>'
                   f'<span class="small">Why: {escape(e["reason"])}</span></div></div>' for e in entries)


def travel_check(team, names, days):
    """Reminders before you go: papers from the guide, crowds from the planner. The app cannot check visas or live traffic."""
    guide, planner = team["guide"], team["planner"]
    gap = "half an hour" if planner == "turbo" else "an hour"
    papers = "Quick check before you go! Carry a valid ID. Coming from another country? Check your visa and travel documents too."
    busy = crowded_stops(days)
    if busy:
        day, stop = busy[0]
        opens, closes = CROWDED[day["island"]]
        crowds = (f"Beware of the crowds! {PLACES[stop['place']]['name']} on {day['day']} starts at {clock(stop['start'])}, and "
                  f"{ISLANDS[day['island']]['name']} is packed from {clock(opens)} to {clock(closes)}. Leave early and don't be late!")
        if len(busy) > 1:
            crowds += f" {len(busy) - 1} more {'stop is' if len(busy) == 2 else 'stops are'} in busy hours too."
    else:
        crowds = f"Good news: no stop starts in the crowded hours. I left at least {gap} between places, so don't be late!"
    return "".join(f'<div class="row">{avatar(who, 52)}<div class="bubble"><b>{names[who]}</b> <span class="tag info">Built-in reminder</span><br>{escape(text)}</div></div>'
                   for who, text in [(guide, papers), (planner, crowds)])


def shelly(text, name="Shelly says"):
    return f'<div class="shelly">{avatar("shelly", 58)}<div><span class="name">{name}</span><br>{text}</div></div>'


def progress(now):
    """The steps of a trip, with the current one highlighted."""
    steps = [("guide", "1. Guide"), ("route", "2. Route"), ("budget", "3. Budget"),
             ("clash", "4. Team vote"), ("done", "5. Your trip")]
    at = [key for key, _ in steps].index(now)
    kind = lambda i: "past" if i < at else "now" if i == at else ""
    return '<div class="path">' + "".join(f'<span class="{kind(i)}">{label}</span>' for i, (_, label) in enumerate(steps)) + "</div>"


def plan_facts(skill, work, trip, other, short=False):
    """The part of a rival's plan that matters most. short is for the space under a battle card."""
    if skill == "guide":
        special = [p for p in work if p not in (other or [])][:4]       # what the rival did not pick
        title = "Only in this plan:" if other and special else "Top picks:"
        shown = (special or work[:4])[:3 if short else 4]
        names = ", ".join(PLACES[p]["name"] for p in shown)
        if short:
            return f"<b>{title}</b> {names}<br><b>All {len(work)} places:</b> {sum(PLACES[p]['price'] for p in work):,} shells"
        pictures = "".join(place_picture(p, "width:100%;border-radius:8px;display:block") for p in shown)
        return f'<b>{title}</b><div class="four">{pictures}</div>{names}<br>{len(work)} places to choose from in all'
    if skill == "planner":
        if short:
            return f"<b>{stops_per_day(work):.1f} stops a day.</b> Latest finish: {clock(max((s['end'] for d in work for s in d['stops']), default=9))}"
        rows = "".join(f'<div><b>{d["day"]}, {ISLANDS[d["island"]]["name"]}:</b> {len(d["stops"])} stops'
                       f'{", from " + clock(d["stops"][0]["start"]) + " to " + clock(d["stops"][-1]["end"]) if d["stops"] else ""}</div>' for d in work)
        return f"<b>{stops_per_day(work):.1f} stops a day</b>{rows}"
    if short:
        return f'<b>{work["cost"]["total"]:,} shells.</b> Bed comfort: {comfort(work):.1f} out of 3'
    beds = ", ".join(work["stays"].values())
    return (f'<b>{work["cost"]["total"]:,} shells</b>, {trip["budget"] - work["cost"]["total"]:,} left over<br>Beds: {beds}'
            f'<br>Comfort: {comfort(work):.1f} out of 3<br>Cut: {", ".join(work["dropped"]) or "nothing"}')


def rival_card(entry, name, skill, trip, best, other=None, label="Recommended"):
    """One rival's plan and score. The score has three parts: trust, fit and what the network has learned."""
    colours = {"Trust": TEAL, "Fit": "#D9861A", "Learned": PURPLE}
    parts = "".join(f'<i style="width:{value}%;background:{colours[k]}"></i>' for k, value in entry["parts"].items())
    words = " ".join(f'<span><i class="key" style="background:{colours[k]}"></i>{k} {value:.0f}</span>' for k, value in entry["parts"].items())
    tag = f'<span class="tag good">{label}</span>' if best else ""
    return (f'<div class="card rival {"best" if best else ""}"><div class="row" style="align-items:center">{avatar(entry["id"], 72)}<div>'
            f'<b style="font-size:1.3rem">{name}</b> {tag}<br><span class="small">Score</span> <b style="font-size:1.3rem">{entry["total"]:g}</b>/100</div></div>'
            f'<div class="parts">{parts}</div><div class="keys small">{words}</div>'
            f'<p class="pitch">"{escape(entry["line"])}"</p><div class="small">{plan_facts(skill, entry["work"], trip, other)}</div></div>')


def feed_post(post, name):
    """One post on the social feed, with its replies. name turns an id into a name."""
    labels = {"job": ("job", "info"), "vouch": ("vouch", "good"), "warning": ("warning", "bad-tag"), "post": ("", "")}
    text, colour = labels[post["kind"]]
    tag = f' <span class="tag {colour}">{text}</span>' if text else ""
    replies = "".join(f'<div class="reply">{avatar(who, 28)}<div><b>{escape(name(who))}:</b> {escape(words)}</div></div>'
                      for who, words in post["replies"])
    return (f'<div class="card"><div class="row" style="align-items:center">{avatar(post["who"], 46)}<div><b>{escape(name(post["who"]))}</b>{tag}'
            f'<br>{escape(post["text"])}</div></div>{replies}</div>')


NODES = {"isla": (60, 60), "penny": (190, 60), "atlas": (125, 175), "blaze": (290, 60), "lux": (420, 60), "turbo": (355, 175),
         "mirage": (90, 300), "hype": (240, 320), "slick": (390, 300)}


def friend_map(net):
    """Who has worked together (teal lines) and who vouches for whom (gold arrows)."""
    parts = ['<svg viewBox="0 0 480 390" font-family="Nunito, Verdana, sans-serif"><rect width="480" height="390" rx="18" fill="#fff"/>',
             '<defs><marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10Z" fill="#C98A12"/></marker></defs>']
    for (a, b), trips in net.shared.items():
        (x1, y1), (x2, y2) = NODES[a], NODES[b]
        parts.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#8CCFC6" stroke-width="{min(14, 3 + 2 * trips)}" stroke-linecap="round"/>')
    for v in net.vouches:
        (x1, y1), (x2, y2) = NODES[v["by"]], NODES[v["for"]]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length      # direction from one agent to the other
        parts.append(f'<path d="M{x1 + 36 * ux - 9 * uy} {y1 + 36 * uy + 9 * ux} Q{(x1 + x2) / 2 - 34 * uy} {(y1 + y2) / 2 + 34 * ux} '
                     f'{x2 - 42 * ux - 9 * uy} {y2 - 42 * uy + 9 * ux}" fill="none" stroke="#C98A12" stroke-width="4" marker-end="url(#tip)"/>')
    for id, (x, y) in NODES.items():
        p = net.profiles[id]
        parts.append(f'<g transform="translate({x - 32} {y - 32}) scale(.64)"><circle cx="50" cy="50" r="49" fill="{AGENT_COLOURS[id]}"/>{FACES[id]}</g>'
                     f'<rect x="{x - 40}" y="{y + 30}" width="80" height="20" rx="10" fill="#fff" opacity=".9"/>'
                     f'<text x="{x}" y="{y + 45}" text-anchor="middle" font-size="14" font-weight="700" fill="{INK}">{p["name"]} {p["trust"]:g}</text>')
    return picture("".join(parts) + "</svg>", "Map of agent friendships and vouches", "width:100%;display:block")


def proof_chart(results):
    """Bad work per 100 trips. One bar for each way of choosing a guide."""
    top = max(r["bad_per_100"] for r in results.values())
    out = '<div class="card"><b style="font-size:1.1rem">Bad work per 100 trips</b><div class="small">Lower is better. Simulated.</div>'
    for name, r in results.items():
        colour = TEAL if name == "Trustaway" else "#A79AA5"
        out += (f'<div class="proof"><span>{name}</span><div><i style="width:{80 * r["bad_per_100"] / top}%;background:{colour}"></i>'
                f'<b>{r["bad_per_100"]:g}</b></div></div>')
    return out + "</div>"


def attack_fight(r, bad_name, run, top):
    """Attacker against the network. Each move appears, gets its stamp, then the trust bar moves."""
    head, out = f'<div class="stage dark" data-run="{run}">{top}', ""
    trust = r["before"][r["bad"]]
    for i, (what, ok, why, after) in enumerate(r["steps"]):
        at = 1.6 + i * 1.6
        colour, word = {True: ("#8A5A00", "ALLOWED"), False: (RED, "BLOCKED"), None: (PURPLE, "PAYS TOO")}[ok]
        change = f"{trust:g} → {after:g}" if after != trust else f"{after:g}"
        bar_colour = TEAL if after >= 45 else GOLD if after >= 30 else RED
        out += (f'<div class="move appear" style="animation-delay:{at}s"><div><b>Move {i + 1}.</b> {escape(what)}'
                f'<div class="small">Why: {escape(why)}</div></div>'
                f'<div class="seal slam" style="color:{colour};animation-delay:{at + .5}s">{word}</div>'
                f'<div><b>Trust {change}</b><div class="bar"><i class="drain" style="--from:{trust}%;width:{after}%;'
                f'background:{bar_colour};animation-delay:{at + .8}s"></i></div></div></div>')
        trust = after
    end = "is suspended" if r["status"] == "suspended" else f"ends with {trust:g} trust"
    verdict = (f'<div style="margin:10px 0 8px"><div class="end appear" style="animation-delay:{1.6 + len(r["steps"]) * 1.6}s">'
               f'The network wins. {bad_name} {end}, trust {r["before"][r["bad"]]:g} → {trust:g}</div></div>')
    return head + verdict + out + "</div>"
