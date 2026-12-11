"""Builds the dashboard as a single static page docs/index.html (for GitHub Pages)."""
import json

from .pfade import DATEN, DOCS, WURZEL, lies_json


def bauen():
    daten = lies_json(DATEN / "ergebnis.json")
    if not daten:
        raise SystemExit("No data. Run `python -m ci collect` and `python -m ci analyze` first.")
    vorlage = (WURZEL / "ci" / "vorlage.html").read_text(encoding="utf-8")
    roh = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(vorlage.replace("/*DATEN*/null", roh), encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    from . import export   # tables for download, linked in the "Sources" tab
    export.schreiben({**daten, "aenderungen_alle": lies_json(DATEN / "aenderungen.json", [])}, DOCS)
    return DOCS / "index.html"
