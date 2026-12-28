# AI log

**AI used:** Claude, to help me build. Gemini, inside the app, as the agents' AI.

**What I used Claude for**
- Reading the brief and comparing ideas
- Writing the code, tests, drawings and README
- Planning and editing the demo video

**What I decided**

*The idea*
- I picked Problem 2, and turned down the first ideas: a college fest, a weekend trip and a sales report
- I chose travel, set on islands with festivals, and the names Trustaway and Festara
- I chose Isla, Atlas and Penny as the team, with deeper personalities, and asked for sneakier bad agents: Mirage, Hype and Slick
- I chose the sunset festival look

*The features*
- Passport stamps, a cancelled ferry as a surprise change, a vote the traveller can overrule, and a penalty for bad work
- Vouching as my bonus feature, because a recommendation should cost you something if you are wrong
- Trust for each island, less trust for repeat jobs, and an experiment to test if trust really helps
- Drawings and reviews for each place, and a layout that works on phones and any screen size

*What I changed after testing it myself*
- Real trips need papers and time for crowds: I asked for the guide to remind you about ID and visas, and the planner to warn you about busy hours
- The app was hard to find your way around: I asked for Shelly the turtle, with a tour and tips
- The agents had no real competition: I asked for rivals with their own names, and kept the final say with the traveller
- The same three agents were always recommended: I asked for this to be fixed
- The fights were not clear and there was too much on one page: I asked for automatic card battles, for good agents too
- I removed two answers from the Rules page that I should explain myself
- Streamlit puts quiet apps to sleep: I asked for a GitHub Action that opens the app every 3 hours and wakes it up
- I cut the tests from 37 to 10, so I can explain every one

*What I asked for after reviews*

I had the app reviewed several times, and sent the points back to be fixed.
- Show evidence, not claims: both plans, Gemini's real reply, the signature and the sum behind each score
- Let anyone try to fake a message
- Let Gemini make real choices for the planners and budget agents too, not only write lines
- Label clearly what is live AI, what is fixed code and what is a scripted attack
- Explain who wins a tie, and label which team vote lines Gemini wrote
- Say that Slick's bad record decided the trust test, not only trust
- Make the two guides' plans more different, and never let Gemini say I like something I did not choose

**What AI got wrong, and what changed**
- Each job had only one honest agent, so there was no real choice: we added Blaze, Turbo and Lux
- The first form favoured the same three agents every time: now nothing is selected in advance
- Mirage was blamed for a fake message without proof: now whoever delivers a message signs it too
- Agents earned trust before the final trip was checked: now trust comes only at the end
- Gemini wrote wrong figures: now only the code writes numbers
- Gemini picked places on islands I had not chosen: now it gets the exact islands
- The code for signing deliveries had a hole: if someone changed a message Isla had delivered, Isla was punished for it. A review found this. The signature now covers the whole message, and a test checks it
- Some Gemini calls hung: the app now asks again, and says when it uses a built-in choice

**An idea of mine that we dropped**
- I asked if Mirage's penalty could go to Isla. We decided against it, because anyone could then ruin a rival by pretending to be them
