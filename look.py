"""How things look: colours, avatars, the map and small HTML pieces. No logic here."""
from base64 import b64encode
from html import escape

from festara import ISLANDS, PLACES, clock

CORAL, TEAL, GOLD, INK, RED = "#EC5B45", "#0F7C78", "#F5B63F", "#402A3C", "#B3261E"
AGENT_COLOURS = {"isla": "#FFC9B8", "penny": "#FFE29A", "atlas": "#A9DDD6",
                 "mirage": "#D9C8E8", "hype": "#FFB3C7", "slick": "#C9CEDA"}
ISLAND_COLOURS = {"melodia": "#EC5B45", "saveura": "#E39A1C", "luminara": "#7B4B94", "velocita": "#0F7C78"}
ISLAND_SPOTS = {"melodia": (165, 105), "saveura": (300, 235), "luminara": (440, 90), "velocita": (580, 215)}

CSS = f"""<style>
.block-container {{max-width: 1120px; padding-top: 5rem;}}
.hero {{background: linear-gradient(100deg, {CORAL}, #F28A4B 55%, {GOLD}); border-radius: 22px; padding: 26px 32px; color: {INK};}}
.hero h1 {{color: {INK}; font-size: 2.7rem; margin: 0; padding: 0; line-height: 1.1;}}
.hero p {{margin: 6px 0 0; font-size: 1.08rem; font-weight: 600;}}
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
.stop {{display: flex; gap: 12px; padding: 6px 0; border-top: 1px dashed #F0DDC8;}}
.visit {{padding: 8px 0; border-top: 1px dashed #F0DDC8;}}
.when {{color: {TEAL}; font-weight: 700; font-size: .9rem;}}
.log {{display: grid; grid-template-columns: 72px 120px 1fr; gap: 10px; padding: 8px 4px; border-bottom: 1px solid #F3E4D3;}}
@media (max-width: 640px) {{.log {{grid-template-columns: 1fr;}} .hero h1 {{font-size: 2rem;}}}}
</style>"""

EYES = '<circle cx="39" cy="50" r="3.4" fill="#402A3C"/><circle cx="61" cy="50" r="3.4" fill="#402A3C"/>'
SMILE = '<path d="M40 62 Q50 71 60 62" fill="none" stroke="#402A3C" stroke-width="3" stroke-linecap="round"/>'
FACE = '<circle cx="50" cy="53" r="25" fill="{}"/>'
FACES = {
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


def bar(value, colour=None):
    colour = colour or (TEAL if value >= 45 else GOLD if value >= 30 else RED)
    return f'<div class="bar"><i style="width:{value}%;background:{colour}"></i></div>'


def stamp(island):
    colour = ISLAND_COLOURS[island]
    return (f'<span class="tag" style="border:2px dashed {colour};color:{colour};background:#fff">'
            f'{ISLANDS[island]["name"]}</span>')


def agent_card(p, status_text):
    kind = {"active": "good", "stopped": "human"}.get(p["status"], "bad-tag")
    stamps = "".join(stamp(s["island"]) for s in p["stamps"]) or "None yet"
    allowed = ", ".join(p["allowed"])
    return f"""<div class="card"><div class="row">{avatar(p["id"], 76)}<div>
        <b style="font-size:1.2rem">{p["name"]}</b> <span class="tag {kind}">{status_text}</span>
        <div class="small">{p["skill"].capitalize()} · owned by {p["owner"]}</div></div></div>
        <p style="margin:10px 0 6px">{p["about"]}</p>
        <div><b>Trust {p["trust"]:g}</b>/100{bar(p["trust"])}</div>
        <div class="small"><b>Allowed to:</b> {allowed}. Nothing else.</div>
        <div class="small" style="margin-top:6px"><b>Passport stamps:</b> {stamps}</div></div>"""


def bubble(chat, name):
    if chat["who"] == "storm":
        return f'<div class="card" style="background:#FFE9BF;border-color:{GOLD}"><b>Storm warning:</b> {escape(chat["text"])}</div>'
    bad = "" if chat["ok"] else f'<div style="color:{RED};margin-top:6px"><b>Rejected:</b> {escape("; ".join(chat["problems"]))}</div>'
    tag = '<span class="tag good">signed and checked</span>' if chat["ok"] else '<span class="tag bad-tag">failed the check</span>'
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
                  f'<b>{p["name"]}</b><div class="small">{p["interest"]} · {price}</div>{gem}</div>')
    if not day["stops"]:
        lines += '<div class="stop small">A free day to wander.</div>'
    return (f'<div class="card" style="border-top:6px solid {colour}"><b>Day {number} · {day["day"]} · {ISLANDS[day["island"]]["name"]}</b>'
            f'{lines}<div class="stop small">Night at {stay}</div></div>')


def log_rows(entries):
    names = {"good": "good", "bad": "bad-tag", "human": "human", "info": "info"}
    return "".join(f'<div class="log"><span class="small">{e["time"]}</span><b>{escape(e["who"])}</b>'
                   f'<div><span class="tag {names[e["kind"]]}">{escape(e["action"])}</span><br>'
                   f'<span class="small">Why: {escape(e["reason"])}</span></div></div>' for e in entries)


def attack_steps(steps):
    out = ""
    for what, ok, why in steps:
        tag = '<span class="tag info">Allowed</span>' if ok else '<span class="tag bad-tag">Blocked</span>'
        out += f'<div class="stop"><div style="width:84px;flex:none">{tag}</div><div>{escape(what)}<div class="small">{escape(why)}</div></div></div>'
    return out
