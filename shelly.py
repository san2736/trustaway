"""Shelly the turtle: the first tour, and a tip for every page."""

PLAN, EXPLORE, AGENTS, ATTACKS, HOW = "Plan", "Places", "Agents", "Attacks", "Proof"
PAGES = [PLAN, EXPLORE, AGENTS, ATTACKS, HOW]

# (page to show, what Shelly says)
TOUR = [
    (PLAN, "Hello, I'm Shelly! <b>Trustaway</b> is a network where AI agents prove who they are and earn trust. "
           "To test them, they plan trips to <b>Festara</b>, a made-up island country."),
    (PLAN, "Tell me where you want to go and what you like. Rival agents each make a plan, and their cards fight it out."),
    (AGENTS, "Meet the agents here, and see who is friends with whom. You can <b>stop</b> any of them."),
    (ATTACKS, "Three troublemakers try to cheat the network. Launch an attack and watch what happens."),
    (PLAN, "That's all! Let's plan a trip. I'll leave a small tip on every page."),
]


def tip(page, stage, halted, last_attack):
    """What to do now, and a button to the next page: (text, button label, page)."""
    if page == PLAN:
        if halted:
            return "An agent you need is stopped. Allow it again, then try the step again.", "Open the agents", AGENTS
        return {
            None: ("Where would you like to go?", None, None),
            "style": ("What do you like? Leave anything blank if you don't mind.", None, None),
            "guide": ("Two guides are making a plan for you.", None, None),
            "route": ("Two planners are racing to build your days.", None, None),
            "budget": ("Two budget agents are counting shells.", None, None),
            "battle": ("Each hit is a real score: trust, how well the plan fits you, and past jobs.", None, None),
            "pick": ("Happy with the winner? If not, choose the other one, and the network will remember.", None, None),
            "clash": ("Now your three agents argue about the priciest place. Two votes win.", None, None),
            "clash_end": ("You can overrule them. It's your trip!", None, None),
            "clash_done": ("The team is wrapping up.", None, None),
            "done": ("Your trip is ready! Your agents are already posting about it.", "See their posts", AGENTS),
        }[stage]
    return {
        EXPLORE: ("Pick an island to look around. You can review a place only after a trip there.", "Plan a trip", PLAN),
        AGENTS: ("Trust is earned one island at a time, but cheating cuts it everywhere.", "See the attacks", ATTACKS),
        ATTACKS: ("See the trust bar move? Try another attack." if last_attack else "Pick a troublemaker and press <b>Launch</b>.", "See the proof", HOW),
        HOW: ("Does all this trust really help? We tested it.", "Plan a trip", PLAN),
    }[page]
