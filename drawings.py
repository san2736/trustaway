"""One small drawing for each place in Festara, built from simple shapes on a 160 x 100 canvas."""

INK, CORAL, TEAL, GOLD, CREAM, PURPLE, GREEN, BROWN, WHITE, GREY = (
    "#402A3C", "#EC5B45", "#0F7C78", "#F5B63F", "#FFF1D9", "#7B4B94", "#5FAE7B", "#8A5638", "#FFFFFF", "#8C93A8")


def dot(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def box(x, y, w, h, fill, round=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{round}" fill="{fill}"/>'


def shape(d, fill):
    return f'<path d="{d}" fill="{fill}"/>'


def line(d, colour=INK, width=2.5):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def note(x, y, fill=INK):
    return dot(x, y, 4, fill) + line(f"M{x + 3.5} {y} V{y - 16} L{x + 11} {y - 13}", fill)


def lantern(x, y, fill=GOLD):
    return line(f"M{x} {y - 13} V{y - 9}", INK, 2) + box(x - 7, y - 9, 14, 17, fill, 5) + box(x - 4, y + 8, 8, 2.5, CORAL)


def tree(x, y, fill=GREEN):
    return box(x - 2.5, y - 16, 5, 18, BROWN) + dot(x, y - 26, 13, fill)


SEA = shape("M0 70 Q10 64 20 70 T40 70 T60 70 T80 70 T100 70 T120 70 T140 70 T160 70 V100 H0Z", "#3FA7A3")
DARK_SEA = SEA.replace("#3FA7A3", "#28617A")
SMOKE = lambda x, y: line(f"M{x} {y} q5 -6 0 -12 t0 -12", WHITE, 3)

PICTURES = {
    # Melodia
    "m1": line("M8 14 Q80 34 152 14", INK, 2) + "".join(shape(f"M{x} {y} h12 l-6 12Z", c) for x, y, c in [(28, 19, CORAL), (58, 24, GOLD), (90, 24, TEAL), (120, 19, PURPLE)])
          + "".join(box(x, 56, 32, 28, c, 3) + f'<ellipse cx="{x + 16}" cy="56" rx="16" ry="6" fill="{CREAM}"/>' + line(f"M{x + 6} 44 L{x + 14} 55 M{x + 27} 43 L{x + 19} 55", BROWN, 3) for x, c in [(18, CORAL), (64, TEAL), (110, PURPLE)]),
    "m2": shape("M56 20 L30 70 H62Z", "#F5B63F66") + shape("M104 20 L98 70 H130Z", "#F5B63F66") + line("M36 72 V20 H124 V72", CORAL, 5) + box(28, 66, 104, 9, BROWN, 2)
          + dot(80, 44, 6, CREAM) + box(74, 50, 12, 17, GOLD, 4) + line("M66 60 L94 52", CORAL, 4) + DARK_SEA.replace("70", "80"),
    "m3": shape("M28 42 L80 14 L132 42Z", CORAL) + box(34, 42, 92, 6, CREAM) + "".join(box(x, 48, 10, 32, CREAM) for x in (40, 62, 88, 110)) + box(28, 80, 104, 7, GREY) + note(77, 38, WHITE),
    "m4": shape("M10 86 Q18 22 78 16 Q142 20 150 86Z", GREY) + shape("M46 86 Q48 44 80 42 Q112 44 114 86Z", INK) + line("M58 60 h26 q8 -2 6 -8 M52 70 h44 q9 0 8 8 M64 78 h20", "#BFE6E1", 3),
    "m5": dot(62, 48, 32, INK) + dot(62, 48, 22, "#5A4257") + dot(62, 48, 11, CORAL) + dot(62, 48, 2.5, CREAM) + box(98, 56, 34, 26, CREAM, 6) + line("M132 62 q12 6 0 14", CREAM, 5) + SMOKE(110, 50) + SMOKE(122, 50) + box(20, 84, 124, 5, BROWN, 2),
    "m6": DARK_SEA + box(14, 66, 132, 8, BROWN, 2) + "".join(box(x, 72, 6, 24, BROWN) for x in (28, 74, 122)) + line("M80 66 V38", GREY, 4) + dot(80, 28, 12, CORAL) + line("M69 28 H91 M80 17 V39", CREAM, 1.5) + note(36, 48, GOLD) + note(112, 46, GOLD),
    "m7": shape("M0 86 V40 Q22 34 38 86Z", GREEN) + shape("M160 90 V60 Q134 56 122 90Z", GREEN) + line("M10 30 L152 58", INK, 2.5) + line("M80 44 V54", INK, 3) + dot(80, 59, 6, "#E3A47C") + box(74, 64, 12, 14, CORAL, 4) + line("M77 78 L70 86 M83 78 L90 84 M75 66 L80 50", INK, 3) + line("M50 46 h-14 M54 54 h-12", WHITE, 3),
    "m8": dot(66, 66, 17, BROWN) + dot(74, 48, 12, BROWN) + dot(68, 62, 6, INK) + line("M76 44 L98 14", INK, 5) + line("M66 68 L98 14", CREAM, 1.2) + '<ellipse cx="122" cy="82" rx="20" ry="5" fill="#402A3C"/>' + shape("M110 82 Q110 68 122 68 Q134 68 134 82Z", INK) + dot(116, 66, 4, GOLD) + dot(127, 62, 4, GOLD) + note(28, 44, PURPLE),
    "m9": box(0, 0, 160, 100, "#2F7F96") + '<g transform="rotate(-9 80 60)">' + line("M44 76 V34 H116 V76", CORAL, 5) + box(36, 74, 88, 8, BROWN) + "</g>" + "".join(dot(x, y, r, "#BFE6E1") for x, y, r in [(24, 40, 4), (30, 24, 3), (134, 34, 5), (140, 18, 3), (80, 20, 3)]) + shape("M66 56 q12 -9 22 0 l8 -6 v12 l-8 -6 q-10 9 -22 0Z", GOLD),
    # Saveura
    "s1": line("M0 18 Q80 40 160 18", CREAM, 1.5) + "".join(dot(x, y, 3.5, GOLD) for x, y in [(20, 23), (48, 28), (80, 30), (112, 28), (140, 23)]) + "".join(box(x + 4, 54, 34, 32, BROWN) + box(x + 4, 66, 34, 20, CREAM) + "".join(shape(f"M{x + i * 14} 46 h14 v10 q-7 7 -14 0Z", c if i != 1 else WHITE) for i in range(3)) for x, c in [(8, CORAL), (59, TEAL), (110, PURPLE)]),
    "s2": '<ellipse cx="80" cy="76" rx="50" ry="14" fill="#8A5638"/>' + box(30, 58, 100, 18, "#B97C4F") + '<ellipse cx="80" cy="58" rx="50" ry="14" fill="#E2B27E"/>' + "".join(shape(f"M{x - 14} 58 Q{x - 12} 42 {x} 40 Q{x + 12} 42 {x + 14} 58 Q{x} 64 {x - 14} 58Z", CREAM) + line(f"M{x} 41 v8 M{x - 5} 45 l3 6 M{x + 5} 45 l-3 6", "#C9A27A", 1.5) for x in (52, 80, 108)) + SMOKE(66, 34) + SMOKE(94, 34),
    "s3": shape("M64 100 Q88 76 74 54 H88 Q104 78 100 100Z", CREAM) + "".join(line(f"M{x} {y} V{y - 20}", GREEN, 3) + dot(x, y - 23, 6, c) + shape(f"M{x} {y - 6} q-10 -2 -11 -9 q10 0 11 9Z M{x} {y - 6} q10 -2 11 -9 q-10 0 -11 9Z", GREEN) for x, y, c in [(22, 70, CORAL), (46, 84, GOLD), (40, 60, PURPLE), (112, 62, GOLD), (124, 86, CORAL), (142, 68, PURPLE)]),
    "s4": shape("M22 46 L62 18 L102 46Z", CORAL) + box(30, 46, 64, 40, CREAM) + box(40, 56, 16, 16, "#9FD3E0") + box(66, 58, 18, 28, BROWN, 2) + '<path d="M106 62 H146 Q146 86 126 86 Q106 86 106 62Z" fill="#402A3C"/>' + line("M102 62 H150", GREY, 4) + SMOKE(118, 54) + SMOKE(134, 54),
    "s5": SEA + "".join(dot(x, y, 9, c) + shape(f"M{x} {y - 8} q3 -7 9 -6 q-2 6 -9 6Z", GREEN) for x, y, c in [(56, 52, GOLD), (74, 48, "#F28A4B"), (92, 52, GOLD), (66, 42, "#F28A4B"), (83, 40, GOLD)]) + shape("M30 58 H124 Q116 82 100 82 H54 Q38 82 30 58Z", BROWN) + line("M118 40 L138 78", INK, 3),
    "s6": shape("M58 48 Q48 26 66 12 Q66 26 76 28 Q74 14 88 4 Q88 22 98 28 Q110 38 100 50Z", CORAL) + shape("M68 48 Q64 36 76 28 Q78 38 86 32 Q96 40 90 50Z", GOLD) + shape("M34 48 H126 Q122 84 80 84 Q38 84 34 48Z", TEAL) + line("M46 50 q6 8 12 0 t12 0 t12 0 t12 0 t12 0", CREAM, 5) + line("M112 14 L94 48 M122 18 L100 48", BROWN, 3) + box(62, 84, 36, 5, INK, 2),
    "s7": "".join(box(x, 12, 6, 80, GREEN) + line(f"M{x} 34 h6 M{x} 54 h6 M{x} 74 h6", INK, 1.5) for x in (12, 26, 128, 142)) + '<path d="M66 20 L74 20 Q82 24 82 40 L82 62 Q82 76 92 74 Q100 72 98 54 L110 48 Q118 88 92 88 Q68 88 70 62 L70 34Z" fill="#F5B63F"/>' + "".join(dot(76, y, 2.6, INK) for y in (38, 48, 58)) + note(98, 32, CREAM) + note(48, 50, CREAM),
    "s8": box(38, 24, 84, 58, "#5B3324", 5) + "".join(box(43 + i * 19.5, 29 + j * 17, 16, 14, "#7A4632", 3) for i in range(4) for j in range(3)) + shape("M92 82 L122 82 V44 L112 52 L108 64 L98 68Z", GOLD) + shape("M96 82 L122 50 V82Z", "#FFD986"),
    "s9": '<g transform="rotate(180 80 50)">' + shape("M34 44 L80 14 L126 44Z", CORAL) + box(42, 44, 76, 38, CREAM) + box(54, 54, 18, 16, "#9FD3E0") + box(86, 54, 18, 28, BROWN) + "</g>" + '<ellipse cx="130" cy="84" rx="14" ry="7" fill="#C98A4B"/>',
    # Luminara
    "l1": DARK_SEA + "".join(lantern(x, y, c) for x, y, c in [(26, 36, GOLD), (56, 22, "#FFD986"), (88, 42, CORAL), (120, 24, GOLD), (142, 46, "#FFD986")]) + "".join(dot(x, 80, 5, GOLD) for x in (40, 84, 124)),
    "l2": box(0, 22, 40, 78, "#C98A62") + box(120, 22, 40, 78, "#A9604A") + box(10, 48, 18, 22, CREAM, 2) + box(132, 48, 18, 22, CREAM, 2) + shape("M58 100 L74 56 H88 L104 100Z", CREAM) + line("M40 20 Q80 34 120 20", INK, 2) + lantern(56, 38, CORAL) + lantern(80, 42, GOLD) + lantern(104, 38, PURPLE),
    "l3": "".join(shape(f"M{x} {y} l16 -44 l16 44Z", c) for x, y, c in [(2, 84, "#1F5B50"), (28, 88, "#2B7565"), (100, 88, "#2B7565"), (128, 84, "#1F5B50"), (66, 80, "#1F5B50")]) + "".join(dot(x, y, 6, "#F5B63F44") + dot(x, y, 2.4, "#FFE58A") for x, y in [(24, 40), (52, 32), (60, 62), (84, 26), (94, 56), (118, 36), (142, 60), (38, 72)]),
    "l4": box(62, 28, 36, 60, "#C98A62") + shape("M56 28 L80 4 L104 28Z", TEAL) + dot(80, 44, 13, CREAM) + line("M80 44 V35 M80 44 L87 48", INK, 2.5) + box(73, 68, 14, 20, BROWN, 6) + line("M52 88 h8 v-9 h8 M100 58 h8", INK, 2),
    "l5": "".join(box(x, y, w, 100 - y, "#5A4B7A") + box(x + 5, y + 7, 4, 5, GOLD) + box(x + w - 10, y + 16, 4, 5, GOLD) for x, y, w in [(2, 40, 26), (30, 52, 22), (110, 46, 24), (136, 34, 24)]) + box(0, 84, 160, 16, BROWN) + '<ellipse cx="80" cy="62" rx="30" ry="7" fill="#FFF1D9"/>' + line("M80 68 V84", CREAM, 4) + box(77, 46, 6, 13, WHITE, 1) + shape("M80 36 q6 6 0 10 q-6 -4 0 -10Z", GOLD) + dot(63, 60, 4, CORAL) + dot(97, 60, 4, CORAL),
    "l6": box(20, 12, 120, 74, CORAL, 4) + box(30, 20, 100, 58, "#FFE9AE", 2) + shape("M54 58 Q66 36 82 48 Q96 26 112 34 Q98 42 100 52 Q88 66 70 60 L58 68Z", INK) + dot(104, 38, 1.8, GOLD) + line("M80 60 V86", INK, 2.5),
    "l7": "".join(dot(x, y, r, c) + "".join(dot(x + a, y + b, r / 4, c) for a, b in [(r + 5, 2), (-r - 4, -4), (3, r + 5), (-6, -r - 4)]) for x, y, r, c in [(40, 38, 15, "#FF5FA2"), (86, 58, 19, "#54E0C7"), (126, 34, 13, "#FFE24D"), (54, 76, 9, "#8D7BFF"), (128, 76, 10, "#FF8A3D")]),
    "l8": box(0, 78, 160, 22, BROWN) + SEA.replace("70", "52") .replace("V100", "V78") + shape("M112 50 h36 l-7 12 h-22Z", CORAL) + shape("M129 46 V18 L146 46Z", CREAM) + '<ellipse cx="60" cy="80" rx="36" ry="11" fill="#FFFFFF"/>' + shape("M36 78 q4 -10 16 -7 q12 -5 18 4 q4 9 -10 10 q-18 4 -24 -7Z", "#FFF8E6") + dot(53, 77, 6, GOLD) + box(74, 73, 18, 4, CORAL, 2) + box(76, 80, 16, 4, CORAL, 2),
    "l9": "".join(box(x, 16, 30, 66, GOLD, 15) + box(x + 4, 20, 22, 58, "#BFE3EA", 11) + line(f"M{x + 9} 40 l9 -12 M{x + 9} 52 l12 -16", WHITE, 2.5) for x in (18, 65, 112)),
    # Velocita
    "v1": shape("M88 62 L118 16 H136 L160 62Z", "#6B4A57") + shape("M118 16 H136 L131 26 L126 20 L121 27Z", CORAL) + box(0, 74, 160, 26, "#5C5866") + line("M8 88 H34 M54 88 H80 M100 88 H126", WHITE, 3) + shape("M26 70 L38 56 H60 L72 64 H92 V76 H26Z", CORAL) + dot(52, 48, 8, GOLD) + box(49, 46, 11, 5, INK, 2) + dot(40, 77, 8, INK) + dot(82, 77, 8, INK) + dot(40, 77, 3, GREY) + dot(82, 77, 3, GREY),
    "v2": SEA + shape("M26 56 H140 Q128 76 112 76 H44Z", WHITE) + shape("M30 62 H137 L133 68 H35Z", CORAL) + shape("M66 56 L78 40 H98 L104 56Z", "#9FD3E0") + line("M6 60 h14 M0 70 h20 M10 50 h12", WHITE, 3) + shape("M118 56 V30 L138 37 L118 44Z", GOLD),
    "v3": shape("M40 50 H120 Q116 76 80 76 Q44 76 40 50Z", INK) + line("M56 74 L46 94 M104 74 L114 94", INK, 4) + line("M36 50 H124", GREY, 4) + "".join(line(f"M{x} 44 h26", BROWN, 2) + box(x + 3, 39, 7, 9, CORAL, 2) + box(x + 11, 39, 6, 9, GREEN, 2) + box(x + 18, 39, 6, 9, GOLD, 2) for x in (48, 84)) + SMOKE(62, 32) + SMOKE(98, 32) + shape("M70 66 q4 -8 8 0 q4 -8 8 0Z", CORAL),
    "v4": shape("M0 90 L44 26 L66 46 L96 46 L118 24 L160 90Z", "#7A6070") + '<ellipse cx="81" cy="58" rx="36" ry="11" fill="#4FB7C4"/>' + line("M62 57 h14 M84 61 h16", WHITE, 2) + line("M30 98 Q50 88 38 78 Q30 70 48 64", CREAM, 4) + tree(134, 92),
    "v5": shape("M12 36 L80 10 L148 36 V88 H12Z", TEAL) + box(28, 44, 104, 44, INK, 3) + shape("M42 76 Q44 66 58 64 L70 54 H94 L106 64 Q120 66 120 76Z", CORAL) + shape("M74 57 H91 L98 64 H67Z", "#9FD3E0") + dot(58, 77, 7, GREY) + dot(104, 77, 7, GREY) + shape("M74 20 h12 q0 11 -6 11 q-6 0 -6 -11Z", GOLD) + box(78, 30, 4, 6, GOLD),
    "v6": line("M80 0 V16", GREY, 2) + dot(80, 32, 17, "#C9CEDA") + line("M64 26 H96 M63 33 H97 M66 41 H94 M72 17 V47 M80 15 V49 M88 17 V47", "#7B8298", 1.2) + "".join(shape(d, c) for d, c in [("M68 46 L28 100 H52Z", "#FF5FA255"), ("M80 50 L68 100 H92Z", "#FFE24D55"), ("M92 46 L108 100 H132Z", "#54E0C755")]) + dot(28, 42, 12, GOLD) + dot(28, 42, 5, INK) + dot(134, 48, 10, CORAL) + dot(134, 48, 4, INK),
    "v7": line("M24 88 V20 M136 88 V20", GREY, 5) + "".join(box(22 + i * 14.5, 16 + j * 9, 14.5, 9, INK if (i + j) % 2 else WHITE) for i in range(8) for j in range(2)) + "".join(dot(x, 58, 6, "#E3A47C") + box(x - 7, 64, 14, 20, c, 4) for x, c in [(56, CORAL), (80, GOLD), (104, "#54B8A8")]) + line("M46 74 L68 66", BROWN, 4) + note(118, 56, CREAM),
    "v8": SEA.replace("70", "50") + shape("M0 100 V76 Q60 60 160 74 V100Z", "#3A3440") + line("M62 86 L74 34", CREAM, 3) + shape("M40 46 Q56 18 84 24 Q108 32 106 60Z", CORAL) + shape("M62 27 Q70 22 84 24 L78 53 L62 50Z", CREAM) + box(92, 82, 32, 6, GOLD, 3),
    "v9": shape("M0 92 L48 16 H78 L112 92Z", "#6B4A57") + shape("M48 16 H78 L70 30 L62 22 L56 30Z", CORAL) + line("M66 24 Q92 34 80 52 Q70 68 104 76 Q126 80 148 80", "#F28A4B", 10) + line("M66 24 Q92 34 80 52 Q70 68 104 76 Q126 80 148 80", GOLD, 3),
}

GROUND = {"melodia": "#F4D9A0", "saveura": "#CFE3A6", "luminara": "#E5CFE8", "velocita": "#D9CDBF"}


def draw(place):
    """Sky (dark for evening places), ground, then the place itself."""
    night = place["opens"] >= 18
    sky = "#2F2A54" if night else "#CDEBF0"
    extra = "".join(dot(x, y, 1.3, WHITE) for x, y in [(14, 12), (44, 8), (100, 10), (150, 26), (6, 34)]) if night else dot(146, 14, 8, "#FFD75E")
    ground = "#4A3F68" if night else GROUND[place["island"]]
    return f'<svg viewBox="0 0 160 100">{box(0, 0, 160, 100, sky)}{extra}{box(0, 82, 160, 18, ground)}{PICTURES[place["id"]]}</svg>'
