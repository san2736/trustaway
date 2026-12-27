# AI log

AI tool used: Claude.

**Used AI for**
- Comparing the three problem statements and reading the brief
- Suggesting task ideas, agent names and personalities
- Writing the code, tests, avatars, map and README

**My decisions**
- Rejected the first task ideas (college fest, weekend trip, sales report)
- Chose travel, because guides earn trust by having been there
- Chose the name, country, islands, look and bonus features
- Asked for deeper personalities and sneakier bad agents
- Asked for a penalty for wrong work
- Tested the first version and found it hard to navigate: chose Shelly the turtle as a guide
- Asked for the disagreement and attacks to be shown as fights
- Chose to focus on the social part: vouching, trust for each island, less trust for repeat jobs, and an experiment
- Saw that the agents had no real competition: added rivals Blaze, Turbo and Lux, with the final say left to the traveller
- Noticed the same three agents were always recommended, and asked for automatic card battles and less on each page
- Got three judge-style reviews of the live app and asked for their fixes. The last one said to show evidence, not claims
- Asked for a phone version, drawings of places and place reviews

**What AI got wrong, and what changed**
- Planned a FastAPI backend we did not need: removed it
- Missed the early bonus deadline: moved the target to 3 PM
- The app crashed when a trip had no messages yet: fixed
- Avatars and the map were invisible, because Streamlit removes raw SVG: now shown as images
- The first version hid the Isla and Penny argument in a small box: changed to a face-off, and later to battles and a team vote
- The live app crashed for pages left open during an update: they now restart cleanly
- The first experiment was unfair to star ratings: fixed, and star ratings now do better late on
- Claimed the network chose agents, when each job had only one honest agent: now two compete
- In the first contest Isla won 87% of the time and learning barely mattered: rebalanced the scores
- Expected learning to catch more cheats. The experiment showed no difference, and the app says so
- The form had Isla's, Atlas's and Penny's strengths already selected, so they kept winning: nothing is selected now
- Old buttons stayed on screen during battles: fixed with a timer
- On the live app, clicking twice while Gemini was writing caused a crash: fixed, and rivals now plan at the same time, so waiting is shorter
- Gemini made Lux thank herself in a post: the code now rejects that
- Cutting one place rebuilt the whole trip, and Penny's signed total was out of date: now only that place goes, and she signs again
- Agents earned trust before the final trip was checked, and two caught cheats stayed active: both fixed
- Blamed Mirage for a fake message without proving who delivered it: whoever delivers now signs too
- Stricter suspensions made the experiment slightly worse (3.8 to 4.4 bad jobs per 100): kept, and shown on the Proof page
- Gemini wrote that 8,650 shells were left when that was the cost: the AI may no longer write any figures
- If Gemini forgot an island, the planner would have been punished for the guide's mistake: fixed, and tested with 300 random AI answers
- A caught cheat still got a bonus for being less tested: removed
- Practice trips gave some agents a head start in learning: learning now starts equal
- Gemini's lines were vague: it now gets the traveller's wishes, the facts and clear rules, plus a backup model
- Day plans were too full on day 1 and empty on day 2: now Atlas plans at most 3 stops a day
- The planners and budget agents only used AI to write lines: Gemini now makes a real choice between plans the code has checked
- The battles showed scores but not the plans or the proof: both plans, the AI's reply and the signature are now visible
- Gemini wrote an unkind phrase about money: such words are now rejected
- On the live app, Gemini picked places on an island that was not in the trip, because our instruction was unclear: it now gets the exact islands and numbers
- The evidence said "Live Gemini" even when a built-in line had replaced Gemini's: it now says so
- The app said "trust decided" the test with Slick, but its past jobs cost it even more: the text now gives both
- The two guides picked almost the same places: they now pick fewer, so their plans differ more. I then rebalanced the route planners

**An idea of mine that changed**
- I asked if Mirage's penalty could go to Isla. We kept it on Mirage, because otherwise anyone could ruin a rival by pretending to be them.
