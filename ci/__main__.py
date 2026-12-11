"""Usage: python -m ci [all|collect|analyze|build|models|keywords <reports.xlsx>]

all       collect + analyze + build (default, this is what the weekly GitHub run does)
collect   fetch pages and news (data/)
analyze   AI analysis, comparison, gaps, summary (data/ergebnis.json)
build     rebuild the dashboard and CSV files (docs/)
models    list the AI models the configured key may use
keywords  import Google Ads keyword reports into config/keywords.yaml
The old German command names (alles, sammeln, auswerten, seite, modelle) still work.
"""
import os
import sys

from .pfade import WURZEL, load_config

ALIASE = {"alles": "all", "sammeln": "collect", "auswerten": "analyze", "seite": "build", "modelle": "models"}


def lade_env():
    """Local settings from .env (on GitHub they come from the repository secrets)."""
    p = WURZEL / ".env"
    if p.exists():
        for zeile in p.read_text(encoding="utf-8").splitlines():
            if "=" in zeile and not zeile.strip().startswith("#"):
                k, v = zeile.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def main():
    lade_env()
    befehl = sys.argv[1] if len(sys.argv) > 1 else "all"
    befehl = ALIASE.get(befehl, befehl)
    if befehl not in ("all", "collect", "analyze", "build", "models", "keywords"):
        sys.exit(__doc__)
    cfg = load_config()
    from . import auswerten, keywords, ki, radar, sammeln, seite
    if befehl == "keywords":   # import Google Ads reports into config/keywords.yaml
        if len(sys.argv) < 3:
            sys.exit("Usage: python -m ci keywords <report1.xlsx> <report2.xlsx> ...")
        keywords.importieren(sys.argv[2:])
        return
    cfg["keywords"] = keywords.laden()                    # Threedy's Google Ads keywords
    cfg["wettbewerber"] += radar.auto_wettbewerber(cfg)   # companies added automatically by the radar
    if befehl == "models":
        for m in ki.modelle():
            print(m)
        return
    if befehl in ("all", "collect"):
        lauf = sammeln.sammeln(cfg)
        print(f"Collected: {lauf['seiten']} pages, {len(lauf['aenderungen'])} changes, {len(lauf['fehler'])} errors, "
              f"{len(lauf.get('archiv', []))} from the Internet Archive")
    if befehl in ("all", "analyze"):
        e = auswerten.auswerten(cfg)
        print(f"Analyzed: {sum(len(f['seiten']) for f in e['firmen'])} pages ({e['modus']})")
    if befehl in ("all", "build"):
        print("Dashboard:", seite.bauen())
    # exit code 1 if no page at all could be fetched -> GitHub sends a failure e-mail
    from .pfade import DATEN, lies_json
    lauf = lies_json(DATEN / "letzter_lauf.json", {})
    if befehl in ("all", "collect") and lauf and lauf.get("seiten", 0) == 0:
        sys.exit("Not a single page could be fetched – please check the sources and the network.")


if __name__ == "__main__":
    main()
