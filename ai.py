"""Optional Gemini. With no key, or if a call fails, agents use their built-in choices and lines."""
import json
import os
import re

import requests

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


STATUS = {"last": "not used yet"}       # shown in the sidebar


def get_key():
    if os.getenv("GEMINI_API_KEY"):
        return os.getenv("GEMINI_API_KEY")
    try:
        import streamlit as st
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


def ask(prompt):
    """Return Gemini's JSON answer as a dictionary, or None if anything goes wrong."""
    key = get_key()
    if not key:
        return None
    try:
        reply = requests.post(
            URL.format(MODEL), headers={"x-goog-api-key": key}, timeout=10,
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json"}})
        reply.raise_for_status()
        STATUS["last"] = "answering"
        answer = json.loads(reply.json()["candidates"][0]["content"]["parts"][0]["text"])
        return answer if isinstance(answer, dict) else None
    except Exception as problem:
        code = getattr(getattr(problem, "response", None), "status_code", None)
        STATUS["last"] = f"failed ({code or type(problem).__name__}), using built-in lines"
        return None


FIGURES = re.compile(r"\d|%|\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|dozen|twenty|thirty|forty|fifty|"
                     r"sixty|seventy|eighty|ninety|hundred|thousand|percent|half|double|twice)\b", re.IGNORECASE)


def safe(line):
    """Accept a line from the AI only if it is short and has no figures. Fixed code writes every number."""
    return line if isinstance(line, str) and 0 < len(line) < 240 and not FIGURES.search(line) else None


def catchphrase(persona, job, backup):
    """One short line of personality. The facts are written by the code and shown next to it."""
    answer = ask(f"You are {persona}. You just finished {job}. Say one short, funny sentence in character, under 15 words. "
                 'Do not describe the plan. Use no numbers, prices, places or times. Reply as JSON: {"line": "..."}')
    return (safe(answer.get("line")) if answer else None) or backup
