"""Optional Gemini. With no key, or if a call fails, agents use their built-in choices and lines."""
import json
import os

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
            URL.format(MODEL), headers={"x-goog-api-key": key}, timeout=15,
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


def say(persona, facts, backup):
    """One short line in the agent's voice. The facts always come from the code."""
    answer = ask(f'You are {persona}. In one friendly sentence under 30 words, say this without '
                 f'adding any facts: "{facts}". Reply as JSON: {{"line": "..."}}')
    line = answer.get("line") if answer else None
    return line if isinstance(line, str) and line else backup
