"""Paths, JSON helpers and the config loader.

The config files use English keys (config/competitors.yaml, config/keywords.yaml). Internally the program
still works with its original German field names, so the stored data in data/ keeps working.
load_config() translates the English keys when reading; nothing else in the code needs to know.
"""
import json
import re
from pathlib import Path

import yaml

WURZEL = Path(__file__).resolve().parent.parent
DATEN = WURZEL / "data"
DOCS = WURZEL / "docs"
PROMPTS = WURZEL / "prompts"
CONFIG = WURZEL / "config" / "competitors.yaml"
KEYWORDS = WURZEL / "config" / "keywords.yaml"

# English config key -> internal key. Keys not listed here (name, region, start, url, news, radar, sitemap, ...) are the same.
CONFIG_KEYS = {
    "settings": "einstellungen",
    "competitors": "wettbewerber",
    "market": "markt",
    "negative_filter": "negativ_filter",
    "keyword_synonyms": "keyword_synonyme",
    "ai_visibility": "ki_sichtbarkeit",
    "questions": "fragen",
    # settings
    "max_pages_per_company": "max_seiten_pro_firma",
    "max_news_per_company": "max_news_pro_firma",
    "news_max_age_days": "news_max_alter_tage",
    "max_own_press_items": "max_eigene_meldungen",
    "schedule_label": "rhythmus",
    "pause_seconds": "pause_sekunden",
    "archive_max_age_days": "archiv_max_alter_tage",
    "page_keywords": "seiten_stichworte",
    "exclude_pages": "seiten_ausschliessen",
    "snapshots_kept": "schnappschuesse_behalten",
    # competitor entries
    "pages": "seiten",
    "language": "sprache",
    "aliases": "aliase",
    "reference": "referenz",
    # radar and negative filter
    "active": "aktiv",
    "auto_add": "automatisch_hinzufuegen",
    "min_threat": "min_gefahr",
    "min_mentions": "min_erwaehnungen",
    "max_auto": "max_automatisch",
    "exclude": "ausschliessen",
    "not_target_markets": "nicht_zielmarkt",
    "market_news": "markt_news",
    "ignore": "ignorieren",
}
NICHT_UEBERSETZEN = {"keyword_synonyms", "keyword_synonyme"}   # keys there are search terms, not settings

# config/keywords.yaml: English key -> internal key
KEYWORD_KEYS = {"updated": "stand", "sources": "quellen", "branded": "marke", "solution": "loesungen",
                "competitor": "wettbewerber", "negative": "negativ", "match_type": "typ", "impressions": "impressionen", "clicks": "klicks"}


def uebersetzen(daten, tabelle):
    """Translate dictionary keys recursively (English -> internal)."""
    if isinstance(daten, list):
        return [uebersetzen(x, tabelle) for x in daten]
    if not isinstance(daten, dict):
        return daten
    return {tabelle.get(k, k): (v if k in NICHT_UEBERSETZEN else uebersetzen(v, tabelle)) for k, v in daten.items()}


def load_config():
    """Read config/competitors.yaml (falls back to the old German file config/wettbewerber.yaml)."""
    pfad = CONFIG if CONFIG.exists() else WURZEL / "config" / "wettbewerber.yaml"
    return uebersetzen(yaml.safe_load(pfad.read_text(encoding="utf-8")) or {}, CONFIG_KEYS)


def lies_json(pfad, standard=None):
    try:
        return json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return standard


def schreib_json(pfad, daten):
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(pfad)


def slug(text):
    s = re.sub(r"^https?://", "", text.lower())
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:90] or "x"
