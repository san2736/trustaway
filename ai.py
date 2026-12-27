"""Optional Gemini. With no key, or if a call fails, agents use their built-in choices and lines."""
import json
import os
import re

import requests

# The first model is quick. If it fails or hits its free limit, the second one is tried.
MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash"]
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
STATUS = {"last": "not used yet"}       # shown in the sidebar


def setting(name):
    """Read a setting from the computer or from Streamlit's Secrets."""
    if os.getenv(name):
        return os.getenv(name)
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def get_key():
    return setting("GEMINI_API_KEY")


def ask(prompt):
    """Return the AI's JSON answer as a dictionary, or None if every model fails."""
    key = get_key()
    if not key:
        return None
    chosen = setting("GEMINI_MODEL")        # optional: put a model name in Secrets to use it first
    for model in dict.fromkeys(([chosen] if chosen else []) + MODELS):
        try:
            reply = requests.post(
                URL.format(model), headers={"x-goog-api-key": key}, timeout=8,
                json={"contents": [{"parts": [{"text": WORLD + prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}})
            reply.raise_for_status()
            answer = json.loads(reply.json()["candidates"][0]["content"]["parts"][0]["text"])
            if isinstance(answer, dict):
                STATUS["last"] = f"answering ({model})"
                return answer
        except Exception as problem:
            code = getattr(getattr(problem, "response", None), "status_code", None)
            STATUS["last"] = f"failed ({code or type(problem).__name__}), using built-in lines"
    return None


FIGURES = re.compile(r"\d|%|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|twenty|thirty|forty|fifty|"
                     r"sixty|seventy|eighty|ninety|hundred|thousand|percent|half|double|twice)\b", re.IGNORECASE)


def safe(line):
    """Accept a line from the AI only if it is short and has no figures. Fixed code writes every number."""
    return line if isinstance(line, str) and 0 < len(line) < 240 and not FIGURES.search(line) else None


# Told to the AI before every request, so all the characters live in the same world and follow the same rules.
WORLD = """You write lines for Trustaway, a playful app where AI travel agents compete to plan trips in Festara, a made-up island country.
Islands: Melodia (music), Saveura (food), Luminara (lanterns), Velocita (racing). Money: shells.
Voice: warm, witty, natural and easy to read aloud. Each character sounds clearly different.
Rules:
- Use only the facts you are given. If you are not sure, leave it out.
- Never write numbers, not even as words. The app shows all figures next to your line.
- Never claim you did something that is not in the facts.
- Never insult a rival. No emojis and no hashtags.

"""


def catchphrase(persona, traveller, job, facts, backup):
    """One short line of personality. The facts are written by the code and shown next to it."""
    answer = ask(f"You are {persona}. {traveller} You just finished {job}. The app already shows these facts: \"{facts}\" "
                 "Add one short, funny closing sentence in character, under 15 words. React to one of those facts, but do not repeat them. "
                 'Reply as JSON: {"line": "..."}')
    return (safe(answer.get("line")) if answer else None) or backup
