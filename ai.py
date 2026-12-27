"""Optional Gemini. With no key, or if a call fails, agents use their built-in choices and lines."""
import json
import os
import re
import time

import requests

# The first model is quick, but sometimes a call hangs, so we stop waiting and ask it again. Then the second model is tried.
TRIES = [("gemini-3.1-flash-lite", 4), ("gemini-3.1-flash-lite", 4), ("gemini-3.5-flash", 8)]      # (model, seconds to wait)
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


def ask(prompt, record=None):
    """Return the AI's JSON answer as a dictionary, or None if every model fails. record keeps the evidence of the call."""
    key = get_key()
    if not key:
        return None
    chosen = setting("GEMINI_MODEL")        # optional: put a model name in Secrets to use it first
    for model, wait in ([(chosen, 8)] if chosen else []) + TRIES:
        started = time.time()
        try:
            reply = requests.post(
                URL.format(model), headers={"x-goog-api-key": key}, timeout=wait,
                json={"contents": [{"parts": [{"text": WORLD + prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}})
            reply.raise_for_status()
            raw = reply.json()["candidates"][0]["content"]["parts"][0]["text"]
            answer = json.loads(raw)
            if isinstance(answer, dict):
                if record is not None:
                    record.update(model=model, seconds=time.time() - started, prompt=WORLD + prompt, reply=raw)
                STATUS["last"] = f"answering ({model})"
                return answer
        except Exception as problem:
            code = getattr(getattr(problem, "response", None), "status_code", None)
            STATUS["last"] = f"failed ({code or type(problem).__name__}), using built-in lines"
    return None


FIGURES = re.compile(r"\d|%|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|twenty|thirty|forty|fifty|"
                     r"sixty|seventy|eighty|ninety|hundred|thousand|percent|half|double|twice)\b", re.IGNORECASE)


UNKIND = re.compile(r"suicid|kill|murder|\b(die|dies|dying|dead|death|deadly|corpse|funeral|grave|hang|hanged|gun|guns|knife|bomb|weapon|shoot|stab|"
                    r"blood|bloody|wound|torture|violen\w*|cancer|disease|illness|sick|insane|crazy|psycho\w*|stroke|heart attack|drunk|drugs?|"
                    r"alcohol|stupid|idiot|hate)\b", re.IGNORECASE)


def safe(line):
    """Accept a line from the AI only if it is short, kind and has no figures. Fixed code writes every number."""
    good = isinstance(line, str) and 0 < len(line) < 240 and not FIGURES.search(line) and not UNKIND.search(line)
    return line if good else None


# Told to the AI before every request, so all the characters live in the same world and follow the same rules.
WORLD = """You write lines for Trustaway, a playful app where AI travel agents compete to plan trips in Festara, a made-up island country.
Islands: Melodia (music), Saveura (food), Luminara (lanterns), Velocita (racing). Money: shells.
Voice: warm, witty, natural and easy to read aloud. Each character sounds clearly different.
Rules:
- Use only the facts you are given. If you are not sure, leave it out.
- Never write numbers, not even as words. The app shows all figures next to your line.
- Never claim you did something that is not in the facts.
- Never say the traveller likes something they did not choose.
- Never insult a rival. No emojis and no hashtags.
- Keep it kind and suitable for children: nothing about death, self-harm, violence, illness, weapons, drugs or alcohol.

"""


def decide(persona, traveller, job, options, record):
    """The AI picks one of several plans that the code has already checked, and says why. Returns (number, line)."""
    listed = "\n".join(f"Option {i + 1}: {text}" for i, text in enumerate(options))
    answer = ask(f"You are {persona}. {traveller} Your job now: {job}. These plans are all possible:\n{listed}\n"
                 "Choose the one that best suits the traveller and your own style. Then give your reason in character, in one short "
                 'sentence under 18 words. Reply as JSON: {"choice": 1, "line": "..."}', record)
    choice = answer.get("choice") if answer else None
    if not isinstance(choice, int) or not 1 <= choice <= len(options):
        return 0, None
    return choice - 1, safe(answer.get("line"))
