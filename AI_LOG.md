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

**What AI got wrong, and what changed**
- Planned a FastAPI backend we did not need: removed it
- Missed the early bonus deadline: moved the target to 3 PM
- The app crashed when a trip had no messages yet: fixed
- Avatars and the map were invisible, because Streamlit removes raw SVG: now shown as images
- Day plans were too full on day 1 and empty on day 2: now at most 3 stops a day

**An idea of mine that changed**
- I asked if Mirage's penalty could go to Isla. We kept it on Mirage, because otherwise anyone could ruin a rival by pretending to be them.
