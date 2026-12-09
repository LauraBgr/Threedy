"""Alle Funde als Tabellen (CSV) für Excel, Power BI oder Google Sheets.

Entspricht der "data capture template" aus dem Projektauftrag: eine Zeile pro Fund,
markiert nach Wettbewerber, Region, Quellentyp, Datum und Thema.
Semikolon als Trenner und BOM, damit deutsches Excel die Dateien per Doppelklick richtig öffnet.
"""
import csv

TRENNER = " | "   # mehrere Werte in einer Zelle

DATEIEN = {
    "findings_pages.csv": "one row per captured page: headline, keywords, claims, CTAs, proof points, themes",
    "findings_news.csv": "one row per news article or own press item",
    "changes.csv": "change log: new pages, changed headlines, new or removed claims",
}


def _zelle(x):
    if isinstance(x, (list, tuple)):
        return TRENNER.join(str(v) for v in x if v not in (None, ""))
    return "" if x is None else str(x)


def _schreiben(pfad, kopf, zeilen):
    with open(pfad, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        w.writerow(kopf)
        for z in zeilen:
            w.writerow([_zelle(z.get(k)) for k in kopf])


def schreiben(daten, ordner):
    """Schreibt die drei CSV-Dateien nach `ordner` und gibt ihre Namen zurück."""
    seiten = []
    for f in daten.get("firmen", []):
        for p in f.get("seiten", []):
            ka = p.get("keyword_arten") or {}
            seiten.append({
                "competitor": f["name"], "home_region": f["region"], "is_threedy": "yes" if f.get("referenz") else "",
                "page_region": p.get("region"), "source_type": p.get("seitentyp"), "language": p.get("sprache"),
                "date_captured": p.get("datum"), "url": p.get("url"), "page_title": p.get("titel"),
                "headline": p.get("hauptbotschaft"), "subheads": p.get("ueberschriften"),
                "keywords": p.get("keywords"), "category_terms": ka.get("kategorie"), "product_terms": ka.get("produkt"), "problem_terms": ka.get("problem"),
                "value_claims": p.get("wertversprechen"), "use_cases": p.get("anwendungsfaelle"), "themes": p.get("themen"),
                "cta_text": p.get("ctas"), "cta_types": p.get("cta_typen"),
                "proof_points": p.get("belege"), "proof_types": p.get("beleg_arten"), "customers": p.get("kunden"), "industries": p.get("branchen"),
                "audience": p.get("zielgruppe"), "tone": p.get("ton"), "clarity_1_5": p.get("klarheit"), "differentiation": p.get("differenzierung"),
                "analysed_by": "keyword fallback" if p.get("ersatz") else "AI",
            })
    _schreiben(ordner / "findings_pages.csv", list(seiten[0].keys()) if seiten else ["competitor"], seiten)

    news = []
    for f in daten.get("firmen", []):
        for a in f.get("news", []):
            news.append({"competitor": f["name"], "home_region": f["region"], "news_region": a.get("region"), "source_type": a.get("herkunft"),
                         "date": a.get("datum"), "publisher": a.get("quelle"), "title": a.get("titel"), "url": a.get("link") or a.get("url")})
    for a in (daten.get("markt") or {}).get("artikel", []):
        news.append({"competitor": "Market", "news_region": a.get("region"), "source_type": a.get("herkunft"),
                     "date": a.get("datum"), "publisher": a.get("quelle"), "title": a.get("titel"), "url": a.get("link") or a.get("url")})
    _schreiben(ordner / "findings_news.csv", ["competitor", "home_region", "news_region", "source_type", "date", "publisher", "title", "url"], news)

    aenderungen = [{"date": a.get("datum"), "competitor": a.get("firma"), "change": a.get("art"), "url": a.get("url"),
                    "headline_before": a.get("botschaft_vorher"), "headline_now": a.get("botschaft_jetzt"),
                    "new_subheads": a.get("neue_ueberschriften"), "removed_subheads": a.get("entfernte_ueberschriften"),
                    "new_themes": a.get("neue_themen"), "removed_themes": a.get("entfernte_themen"),
                    "new_claims": a.get("neue_aussagen"), "removed_claims": a.get("entfernte_aussagen"),
                    "new_industries": a.get("neue_branchen"), "removed_industries": a.get("entfernte_branchen"),
                    "new_cta_types": a.get("neue_ctas"), "removed_cta_types": a.get("entfernte_ctas")}
                   for a in daten.get("aenderungen_alle", daten.get("aenderungen", []))]
    _schreiben(ordner / "changes.csv", list(aenderungen[0].keys()) if aenderungen else ["date"], aenderungen)
    return list(DATEIEN)
