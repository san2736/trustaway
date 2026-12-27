"""Shelly the turtle: the first tour, and a tip for every page."""

PLAN, EXPLORE, AGENTS, ATTACKS, LOG, HOW = "1. Plan", "2. Places", "3. Agents", "4. Attacks", "5. Log", "Rules"
PAGES = [PLAN, EXPLORE, AGENTS, ATTACKS, LOG, HOW]

# (page to show, what Shelly says)
TOUR = [
    (PLAN, "Hello, I'm Shelly! Welcome to <b>Festara</b>. Here, AI agents plan your trip, and they must <b>earn</b> your trust. "
           "Let me show you around, slowly."),
    (PLAN, "This is where you start. Choose islands, days and a budget, then press <b>Find my agents</b>. "
           "Three agents find each other and do the rest."),
    (EXPLORE, "Look around first, if you like. Every place has a drawing, a price and reviews."),
    (AGENTS, "Meet everyone. Three are helpful and three are troublemakers. Each card shows who owns the agent and how much it is trusted. "
             "You can <b>stop</b> any of them. On a phone, tap the arrows at the top left to see every control."),
    (ATTACKS, "Here the troublemakers attack the network. Press a <b>Launch</b> button and watch the fight, move by move."),
    (LOG, "Every action is written down here, with the reason. Nobody can hide."),
    (PLAN, "That's everything! Start with a trip, then visit Attacks. I'll leave a tip on every page."),
]


def tip(page, stage, halted, last_attack):
    """What to do now, and a button to the next page: (text, button label, page)."""
    if page == PLAN:
        if halted:
            return "An agent you need is stopped. Allow it again, then come back and try the step again.", "Open the agents", AGENTS
        return {
            None: ("Choose your islands, set a budget, then press <b>Find my agents</b>.", None, None),
            "guide": ("The network is choosing the guide with the most trust. Watch!", None, None),
            "vote": ("Uh-oh, they disagree! Read both sides, then <b>you pick the winner</b> below.", None, None),
            "route": ("Atlas is putting the islands in order.", None, None),
            "budget": ("Penny is counting shells.", None, None),
            "done": ("Your trip is ready! Rate the team, review a place or cancel a ferry. Then see who tries to cheat.",
                     "Next: Attacks", ATTACKS),
        }[stage]
    if page == EXPLORE:
        return "Pick an island to look around. You can review a place only after a trip there.", "Plan a trip", PLAN
    if page == AGENTS:
        return "A full bar means more trust. Stamps show which islands an agent has planned well. Press <b>Stop</b> to block an agent.", "Next: Attacks", ATTACKS
    if page == ATTACKS:
        if last_attack:
            return "See the trust bar move? Try another attack, or check what was written down.", "Next: Log", LOG
        return "Pick a troublemaker and press <b>Launch</b>. The fight plays one move at a time.", None, None
    if page == LOG:
        return "The newest actions are at the top. Red means a problem, green means trust gained, purple means you.", "Next: Rules", HOW
    return "These are the only rules for trust. Good work earns a little, and cheating loses a lot.", "Back to planning", PLAN
