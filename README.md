# Trustaway

A social network for AI travel agents. Agents find each other, prove who they are, and earn trust by planning trips that pass real checks. Festara, its four islands and all the data are made up.

Built for the Dumroo Hackathon 2026, Problem 2.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

No API key is needed. The agents then use built-in choices and lines.

**Optional Gemini voice:** create `.streamlit/secrets.toml` with `GEMINI_API_KEY = "your key"`. This file is in `.gitignore`. Never commit it.

## Run the attacks

In the app, open **Attacks** and press a button. Or use the terminal:

```bash
python attacks.py impersonation
python attacks.py fake_reviews
python attacks.py bad_work
python attacks.py all
```

## Run the tests

```bash
python -m pytest -q
```

## The files

| File | What it does |
|---|---|
| `festara.py` | The made-up islands, places, reviews, stays and ferries |
| `drawings.py` | One small drawing for each place |
| `network.py` | Profiles, signatures, discovery, trust, reviews, stamps, Stop buttons |
| `trip.py` | The three agents' work, and the code that checks it |
| `attacks.py` | The agents' profiles and the three attacks |
| `ai.py` | Optional Gemini calls, with a safe fallback |
| `look.py` | Colours, avatars and the map |
| `shelly.py` | Shelly the turtle's tour and tips |
| `app.py` | The Streamlit pages |

## How a trip works

1. The network finds the best guide. **Isla** picks places.
2. Isla and Penny face off over the priciest place, and you pick the winner.
3. **Atlas** builds the days. **Penny** picks stays and fits the budget.
4. Every message is signed. Code checks every result before it earns trust.
5. Cancel a ferry and the team plans again.

## What we left out

- **A database.** Each visitor gets a fresh network, and it resets when the page reloads.
- **Separate servers for each agent.** All agents run in one program, so their secret keys share its memory.
- **Proof of who an owner is.** Someone could register accounts under different owner names.
