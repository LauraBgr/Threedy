"""Scorecard nach den festen Bewertungskriterien und die KPIs aus dem Projektdokument."""
import datetime as dt


def _rel(wert, maximum):
    """1 bis 5 relativ zum besten Wert aller Firmen."""
    return 1 + round(4 * wert / maximum) if maximum else 1


import re
from urllib.parse import urlparse

VERGLEICHSFELDER = (("themen", "Themes"), ("cta_typen", "CTA types"), ("beleg_arten", "Proof types"), ("wertversprechen", "Value claims"))
LAENDERTEIL = re.compile(r"^/(?:[a-z]{2}(?:[-_][a-z]{2})?)(?=/|$)", re.I)   # /de/, /de-de/, /en-us/, /en_GB/


def _seitenschluessel(url):
    """Gleiche Seite in anderer Länderversion = gleicher Schlüssel: /en-us/products/x/ und /de-de/products/x/ -> products/x"""
    u = urlparse(url)
    return u.netloc.lower().removeprefix("www.") + LAENDERTEIL.sub("", u.path).rstrip("/")


def regionalvergleich(f):
    """Dieselbe Firma in zwei Versionen: EU- gegen US-Seiten, sonst Deutsch gegen Englisch.
    Verglichen werden nur Seitenpaare (dieselbe Seite in zwei Länderversionen), damit ungleich viele Seiten
    keine Schein-Unterschiede erzeugen. Liefert je Feld, was nur auf einer Seite vorkommt."""
    regionen = {p["region"] for p in f["seiten"]}
    if {"EU", "USA"} <= regionen:
        art, a, b, gruppe = "region", "EU", "USA", lambda p: p["region"]
    else:
        sprachen = {(p.get("sprache") or "")[:2].lower() for p in f["seiten"]}
        if not {"de", "en"} <= sprachen:
            return None
        art, a, b, gruppe = "sprache", "DE", "EN", lambda p: (p.get("sprache") or "")[:2].upper()
    pa = [p for p in f["seiten"] if gruppe(p) == a]
    pb = [p for p in f["seiten"] if gruppe(p) == b]
    gemeinsam = {_seitenschluessel(p["url"]) for p in pa} & {_seitenschluessel(p["url"]) for p in pb}
    pa = [p for p in pa if _seitenschluessel(p["url"]) in gemeinsam]
    pb = [p for p in pb if _seitenschluessel(p["url"]) in gemeinsam]
    if not gemeinsam:
        return {"art": art, "a": a, "b": b, "paare": 0, "unterschiede": [], "klar": 0}
    menge = lambda seiten, feld: {x for p in seiten for x in p.get(feld, [])}
    unterschiede = []
    for feld, label in VERGLEICHSFELDER:
        ma, mb = menge(pa, feld), menge(pb, feld)
        if ma - mb or mb - ma:
            unterschiede.append({"feld": feld, "label": label, "nur_a": sorted(ma - mb)[:8], "nur_b": sorted(mb - ma)[:8]})
    kurz = lambda seiten: {"seiten": len(seiten), "botschaften": [p["hauptbotschaft"] for p in seiten if p.get("hauptbotschaft")][:3],
                           "ctas": list(dict.fromkeys(c for p in seiten for c in p.get("ctas", [])))[:6],
                           "toene": sorted({p["ton"] for p in seiten if p.get("ton")}),
                           "urls": [p["url"] for p in seiten]}
    # "klar" = Unterschiede bei festen Kategorien (Themen, CTA-Typen, Belegarten); freie Formulierungen zählen nicht
    klar = sum(len(u["nur_a"]) + len(u["nur_b"]) for u in unterschiede if u["feld"] != "wertversprechen")
    return {"art": art, "a": a, "b": b, "paare": len(gemeinsam), "gruppe_a": kurz(pa), "gruppe_b": kurz(pb), "unterschiede": unterschiede, "klar": klar}


def scorecard(firmen, log):
    """Ein Wert 1–5 je Firma und Kriterium, mit kurzer Begründung (für den Tooltip)."""
    liste = [f for f in firmen if f["seiten"]]
    kw = {f["name"]: len({k for p in f["seiten"] for k in p["keywords"]}) for f in liste}
    bel = {f["name"]: len(f["belege"]) + len(f["kunden"]) + 2 * len(f.get("beleg_arten", {})) for f in liste}
    aend = {f["name"]: sum(1 for a in log if a["firma"] == f["name"] and a["art"] in ("geändert", "neue Seite")) for f in liste}
    zeilen = []
    for f in liste:
        typen = {p["seitentyp"] for p in f["seiten"]}
        artikel = [a for a in f.get("news", []) if a.get("herkunft") != "Website"]
        eigene = [a for a in f.get("news", []) if a.get("herkunft") == "Website"]
        sprachen = {(p.get("sprache") or "")[:2] for p in f["seiten"] if p.get("sprache")}
        regionen = {p["region"] for p in f["seiten"]}
        punkte = min(2, len(typen) / 2) + (len(artikel) >= 5) + bool(eigene) + (len(sprachen) > 1 or len(regionen) > 1)
        rv = f.get("regional_vergleich")
        if rv and rv["paare"]:
            wie = "EU vs. US" if rv["art"] == "region" else "German vs. English"
            regional, r_text = 2 + min(3, rv["klar"] // 3), f"{rv['paare']} page pairs {wie}: {rv['klar']} differing themes, CTA or proof types"
        elif rv:
            regional, r_text = 1, "regional versions captured, but no matching page pair to compare"
        else:
            regional, r_text = 1, "only one regional or language version captured"
        ctas = len(f["cta_typen"])
        zeilen.append({"firma": f["name"], "region": f["region"], "referenz": f["referenz"], "werte": {
            "abdeckung": [min(5, 1 + round(punkte)), f"{len(typen)} page types, {len(artikel)} articles, {len(eigene)} own press items, {len(sprachen)} languages"],
            "keywords": [_rel(kw[f["name"]], max(kw.values())), f"{kw[f['name']]} distinct keywords"],
            "klarheit": [round(f["klarheit"]) if f.get("klarheit") else None, f"AI rating {f.get('klarheit') or '–'} of 5 (average over pages)"],
            "belege": [_rel(bel[f["name"]], max(bel.values())), f"{len(f['belege'])} proof points, {len(f['kunden'])} named customers, {len(f.get('beleg_arten', {}))} proof types"],
            "regional": [regional, r_text],
            "cta": [min(5, max(1, ctas)), f"{ctas} CTA types"],
            "aenderungen": [min(5, 1 + aend[f["name"]]), f"{aend[f['name']]} changes or new pages detected"],
        }})
    return {"kriterien": [["abdeckung", "Source coverage"], ["keywords", "Keyword visibility"], ["klarheit", "Messaging clarity"], ["belege", "Proof points"],
                          ["regional", "Regional variation"], ["cta", "CTA strategy"], ["aenderungen", "Change activity"]], "zeilen": zeilen}


def kpis(cfg, firmen, luecken, log, fehler, ads=None):
    andere = [f for f in firmen if f["seiten"] and not f["referenz"]]
    eu = [f for f in andere if f["region"] == "EU"]
    us = [f for f in andere if f["region"] == "USA"]
    anteil = lambda g, t: sum(1 for f in g if f["themen"].get(t)) / len(g) if g else 0
    themen = {t for f in andere for t in f["themen"]}
    wiederkehrend = sorted(t for t in themen if sum(1 for f in andere if f["themen"].get(t)) >= 2)
    claims = {}
    for f in andere:
        for w, _ in f.get("wertversprechen", []):
            claims.setdefault(w, set()).add(f["name"])
    claims_wdh = [w for w, fs in claims.items() if len(fs) >= 2]
    regional = sorted(t for t in themen if abs(anteil(eu, t) - anteil(us, t)) >= 0.34)
    # dazu: dieselbe Firma zeigt in EU und USA unterschiedliche Themen, CTA- oder Belegarten
    paare = [f for f in andere if (f.get("regional_vergleich") or {}).get("art") == "region" and f["regional_vergleich"]["paare"]]
    je_firma = [f"{f['name']}: {u['label'].lower()} {'EU only' if seite == 'nur_a' else 'USA only'}: {x}"
                for f in paare for u in f["regional_vergleich"]["unterschiede"] if u["feld"] != "wertversprechen"
                for seite in ("nur_a", "nur_b") for x in u[seite]]
    t_luecken = [z["thema"] for z in luecken.get("themen_tabelle", []) if z["status"] in ("luecke", "schwach")]
    cta_luecken = [c["typ"] for c in luecken.get("ctas", []) if not c["threedy"] and len(c["firmen"]) >= 2]
    kw_luecken = luecken.get("keywords", [])
    empf = len(((luecken.get("ki") or {}).get("empfehlungen")) or [])
    takt = (cfg.get("einstellungen") or {}).get("rhythmus", "weekly (Mondays)")
    return [
        {"name": "Competitors tracked", "wert": len(andere), "detail": f"{len(eu)} EU · {len(us)} USA", "definition": "Count of competitors actively monitored across Europe and the United States."},
        {"name": "Keywords per competitor", "wert": round(sum(len({k for p in f["seiten"] for k in p["keywords"]}) for f in andere) / max(1, len(andere)), 1),
         "detail": "average distinct keywords", "definition": "Number of meaningful keywords, keyword phrases and category terms captured for each competitor."},
        {"name": "Recurring messaging themes", "wert": len(wiederkehrend) + len(claims_wdh), "detail": f"{len(wiederkehrend)} themes + {len(claims_wdh)} value claims used by ≥ 2 competitors",
         "definition": "Count of repeated positioning themes identified across competitor materials."},
        {"name": "Regional differences", "wert": len(regional) + len(je_firma),
         "detail": f"{len(regional)} themes with ≥ 34 pt gap between EU and US vendors · {len(je_firma)} differences between EU and US sites of {len(paare)} vendors",
         "definition": "Number of clear differences found between EU and US messaging or keyword strategy.", "liste": regional + je_firma},
        {"name": "Gaps for Threedy", "wert": len(t_luecken) + len(cta_luecken) + min(10, len(kw_luecken)), "detail": f"{len(t_luecken)} themes · {len(cta_luecken)} CTA types · {min(10, len(kw_luecken))} keywords · {empf} AI recommendations",
         "definition": "Number of actionable whitespace opportunities identified for messaging, SEO or paid media."},
        *([{"name": "Ads keywords on Threedy's pages", "wert": f"{sum(z['threedy'] for z in ads['ziele'] if z['gruppe'] == 'loesungen')}/{ads['anzahl']['loesungen']}",
             "detail": f"{sum(z['status'] == 'luecke' for z in ads['ziele'])} used by competitors but not by Threedy",
             "definition": "Solution keywords Threedy buys in Google Ads that appear word for word on Threedy's captured pages."}] if ads and ads.get("aktiv") else []),
        {"name": "Update frequency", "wert": takt, "detail": f"last run {dt.date.today().isoformat()} · {len(fehler)} capture errors", "definition": "How often the dashboard, dataset and change log are refreshed."},
    ]
