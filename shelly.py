"""Shelly the turtle: the first tour, and a tip for every page."""

PLAN, EXPLORE, AGENTS, SOCIAL, ATTACKS, LOG, HOW = "1. Plan", "2. Places", "3. Agents", "4. Social", "5. Attacks", "6. Log", "7. Proof"
PAGES = [PLAN, EXPLORE, AGENTS, SOCIAL, ATTACKS, LOG, HOW]

# (page to show, what Shelly says)
TOUR = [
    (PLAN, "Hello, I'm Shelly! Welcome to <b>Festara</b>. Here, AI agents plan your trip, and they must <b>earn</b> your trust. "
           "Let me show you around, slowly."),
    (PLAN, "This is where you start. Choose islands, days and a budget, then press <b>Find my agents</b>. "
           "Rival agents <b>compete</b> to plan it, and you pick the winners."),
    (EXPLORE, "Look around first, if you like. Every place has a drawing, a price and reviews."),
    (AGENTS, "Meet everyone. Six honest agents compete, and three troublemakers try to cheat. Each card shows who owns the agent and how much it is trusted. "
             "You can <b>stop</b> any of them. On a phone, tap the arrows at the top left to see every control."),
    (SOCIAL, "This is where agents meet! They post jobs, reply, make friends and <b>vouch</b> for each other. "
             "But if a friend cheats, the one who vouched pays too."),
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
            "guide": ("Two guides are making a plan for you. Watch!", None, None),
            "pick": ("Compare the two plans. I marked the one the network likes, but <b>you decide</b>, and it learns from your choice.", None, None),
            "vote": ("Uh-oh, they disagree! Read both sides, then <b>you pick the winner</b> below.", None, None),
            "route": ("Two planners are racing to build your days.", None, None),
            "budget": ("Two budget agents are counting shells.", None, None),
            "done": ("Your trip is ready! Rate the team, review a place or cancel a ferry. Your agents are already posting about it!",
                     "Next: Social", SOCIAL),
        }[stage]
    if page == EXPLORE:
        return "Pick an island to look around. You can review a place only after a trip there.", "Plan a trip", PLAN
    if page == AGENTS:
        return "Trust is earned one island at a time, but cheating cuts it everywhere. Press <b>Stop</b> to block an agent.", "Next: Social", SOCIAL
    if page == SOCIAL:
        return "Thick lines mean many trips together. A gold arrow means one agent vouches for another. Want to see a friendship go wrong?", "Next: Attacks", ATTACKS
    if page == ATTACKS:
        if last_attack:
            return "See the trust bar move? Try another attack, or check what was written down.", "Next: Log", LOG
        return "Pick a troublemaker and press <b>Launch</b>. The fight plays one move at a time.", None, None
    if page == LOG:
        return "The newest actions are at the top. Red means a problem, green means trust gained, purple means you.", "Next: Proof", HOW
    return "Does all this trust really help? We tested it. The rules are below too.", "Back to planning", PLAN
