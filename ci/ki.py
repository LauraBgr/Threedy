"""Access to the AI via an OpenAI-compatible API (GWDG during the project, any provider later).

Settings via environment variables (locally in .env, on GitHub as repository secrets):
  AI_BASE_URL    e.g. https://chat-ai.academiccloud.de/v1   (GWDG SAIA) or https://api.openai.com/v1
  AI_API_KEY     API key
  AI_MODEL       model name, e.g. from `python -m ci models`
  AI_DELAY_SECONDS  optional, minimum seconds between two requests (default 6.7 = about 9 per minute)
The old German names (KI_BASIS_URL, KI_SCHLUESSEL, KI_MODELL, KI_ABSTAND_SEKUNDEN) still work.
Without a key the system runs in fallback mode without AI (simple keyword matching).
"""
import json
import os
import re
import time

import requests


def _env(neu, alt):
    """English variable name first, the old German one as a fallback."""
    return os.environ.get(neu) or os.environ.get(alt) or ""


def konfiguration():
    return {
        # empty values (e.g. GitHub secrets that are not set) count as missing
        "basis": (_env("AI_BASE_URL", "KI_BASIS_URL") or "https://chat-ai.academiccloud.de/v1").rstrip("/"),
        "schluessel": (_env("AI_API_KEY", "KI_SCHLUESSEL") or "").strip(),
        "modell": (_env("AI_MODEL", "KI_MODELL") or "qwen3-30b-a3b-instruct-2507").strip(),
    }


def verfuegbar():
    return bool(konfiguration()["schluessel"])


def modelle():
    k = konfiguration()
    r = requests.get(f"{k['basis']}/models", headers={"Authorization": f"Bearer {k['schluessel']}"}, timeout=30)
    r.raise_for_status()
    return [m.get("id") for m in r.json().get("data", [])]


_letzte_anfrage = [0.0]


def _takt():
    """At most about 9 requests per minute (GWDG limit: 10 per minute). Adjustable via AI_DELAY_SECONDS."""
    abstand = float(_env("AI_DELAY_SECONDS", "KI_ABSTAND_SEKUNDEN") or 6.7)
    warten = abstand - (time.time() - _letzte_anfrage[0])
    if warten > 0:
        time.sleep(warten)
    _letzte_anfrage[0] = time.time()


def fragen(prompt, json_antwort=True, versuche=2):
    """Send a prompt to the AI. With json_antwort the answer is parsed as JSON."""
    k = konfiguration()
    letzter = None
    for i in range(versuche):
        try:
            _takt()
            r = requests.post(f"{k['basis']}/chat/completions", timeout=(15, 120),
                              headers={"Authorization": f"Bearer {k['schluessel']}", "Content-Type": "application/json"},
                              json={"model": k["modell"], "temperature": 0.1,
                                    "messages": [{"role": "user", "content": prompt}]})
            if r.status_code == 429:          # rate limit reached: wait until allowed again
                time.sleep(min(120, float(r.headers.get("Retry-After") or 30 * (i + 1)))); continue
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            if not json_antwort:
                return text.strip()
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
            return json.loads(text[text.find("{"): text.rfind("}") + 1])
        except Exception as ex:
            letzter = ex
            time.sleep(3)
    raise RuntimeError(f"AI request failed: {letzter}")
