"""All findings as tables (CSV) for Excel, Power BI or Google Sheets.

Corresponds to the "data capture template" from the project brief: one row per finding,
tagged by competitor, region, source type, date and theme.
Semicolon as separator plus BOM, so that Excel with German regional settings opens the files correctly by double-click.
With English regional settings use Data -> From Text/CSV and choose the semicolon as delimiter.
"""
import csv

TRENNER = " | "   # several values in one cell

DATEIEN = {
    "findings_pages.csv": "one row per captured page: headline, keywords, claims, CTAs, proof points, themes",
    "findings_news.csv": "one row per news article or own press item",
    "changes.csv": "change log: new pages, changed headlines, new or removed claims",
}


# English labels for the internal (partly German) keys, the same as in the dashboard (ci/vorlage.html)
THEMES = {"browserbasiert": "Browser-based", "streaming_grosser_daten": "Streaming large data", "multi_cad_formate": "Multi-CAD formats",
          "design_review": "Design review", "zusammenarbeit": "Collaboration", "digitaler_zwilling": "Digital twin", "ki_und_agenten": "AI & agents",
          "ar_vr": "AR/VR", "service_und_wartung": "Service & maintenance", "fertigung_und_produktion": "Manufacturing",
          "vertrieb_und_marketing": "Sales & marketing", "plm_integration": "PLM integration", "sdk_und_api": "SDK & API", "cloud_und_saas": "Cloud & SaaS",
          "sicherheit_und_datenschutz": "Security & privacy", "skalierbarkeit_enterprise": "Enterprise scale", "nachhaltigkeit": "Sustainability",
          "kosten_und_roi": "Cost & ROI"}
CTAS = {"demo": "Demo", "testversion": "Free trial", "kontakt_vertrieb": "Contact sales", "video": "Video", "dokumentation": "Documentation",
        "download": "Download", "event": "Event", "preise": "Pricing", "newsletter": "Newsletter", "sonstiges": "Other"}
PAGETYPES = {"startseite": "Homepage", "produkt": "Product", "loesung": "Solution", "branche": "Industry", "preis": "Pricing",
             "vergleich": "Comparison", "presse": "Press", "blog": "Blog", "sonstiges": "Other"}
PROOFS = {"kundenlogos": "Customer logos", "fallstudie": "Case studies", "zahlen": "Quantified claims", "zertifikat": "Certifications",
          "auszeichnung": "Awards", "partner": "Partners", "enterprise": "Enterprise claims", "sicherheit": "Security language",
          "technische_tiefe": "Technical depth", "roi": "ROI framing"}
TONES = {"technisch": "Technical", "nutzen_und_roi": "Benefit & ROI", "visionaer": "Visionary", "vertrauen_und_sicherheit": "Trust & security",
         "einfach_und_zugaenglich": "Simple & accessible"}
CHANGES = {"neu erfasst": "First captured", "geändert": "Changed", "neue Seite": "New page"}
SOURCES = {"Website": "Own website"}


def _en(x, tabelle):
    """Internal key(s) -> English label(s); unknown values stay as they are."""
    if isinstance(x, (list, tuple)):
        return [tabelle.get(v, v) for v in x]
    return tabelle.get(x, x) if x is not None else x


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
    """Writes the three CSV files to `ordner` and returns their names."""
    seiten = []
    for f in daten.get("firmen", []):
        for p in f.get("seiten", []):
            ka = p.get("keyword_arten") or {}
            seiten.append({
                "competitor": f["name"], "home_region": f["region"], "is_threedy": "yes" if f.get("referenz") else "",
                "page_region": p.get("region"), "source_type": _en(p.get("seitentyp"), PAGETYPES), "language": p.get("sprache"),
                "date_captured": p.get("datum"), "url": p.get("url"), "page_title": p.get("titel"),
                "headline": p.get("hauptbotschaft"), "subheads": p.get("ueberschriften"),
                "keywords": p.get("keywords"), "category_terms": ka.get("kategorie"), "product_terms": ka.get("produkt"), "problem_terms": ka.get("problem"),
                "value_claims": p.get("wertversprechen"), "use_cases": p.get("anwendungsfaelle"), "themes": _en(p.get("themen"), THEMES),
                "cta_text": p.get("ctas"), "cta_types": _en(p.get("cta_typen"), CTAS),
                "proof_points": p.get("belege"), "proof_types": _en(p.get("beleg_arten"), PROOFS), "customers": p.get("kunden"), "industries": p.get("branchen"),
                "audience": p.get("zielgruppe"), "tone": _en(p.get("ton"), TONES), "clarity_1_5": p.get("klarheit"), "differentiation": p.get("differenzierung"),
                "analysed_by": "keyword fallback" if p.get("ersatz") else "AI",
            })
    _schreiben(ordner / "findings_pages.csv", list(seiten[0].keys()) if seiten else ["competitor"], seiten)

    news = []
    for f in daten.get("firmen", []):
        for a in f.get("news", []):
            news.append({"competitor": f["name"], "home_region": f["region"], "news_region": a.get("region"), "source_type": _en(a.get("herkunft"), SOURCES),
                         "date": a.get("datum"), "publisher": a.get("quelle"), "title": a.get("titel"), "url": a.get("link") or a.get("url")})
    for a in (daten.get("markt") or {}).get("artikel", []):
        news.append({"competitor": "Market", "news_region": a.get("region"), "source_type": a.get("herkunft"),
                     "date": a.get("datum"), "publisher": a.get("quelle"), "title": a.get("titel"), "url": a.get("link") or a.get("url")})
    _schreiben(ordner / "findings_news.csv", ["competitor", "home_region", "news_region", "source_type", "date", "publisher", "title", "url"], news)

    aenderungen = [{"date": a.get("datum"), "competitor": a.get("firma"), "change": _en(a.get("art"), CHANGES), "url": a.get("url"),
                    "headline_before": a.get("botschaft_vorher"), "headline_now": a.get("botschaft_jetzt"),
                    "new_subheads": a.get("neue_ueberschriften"), "removed_subheads": a.get("entfernte_ueberschriften"),
                    "new_themes": _en(a.get("neue_themen"), THEMES), "removed_themes": _en(a.get("entfernte_themen"), THEMES),
                    "new_claims": a.get("neue_aussagen"), "removed_claims": a.get("entfernte_aussagen"),
                    "new_industries": a.get("neue_branchen"), "removed_industries": a.get("entfernte_branchen"),
                    "new_cta_types": _en(a.get("neue_ctas"), CTAS), "removed_cta_types": _en(a.get("entfernte_ctas"), CTAS)}
                   for a in daten.get("aenderungen_alle", daten.get("aenderungen", []))]
    _schreiben(ordner / "changes.csv", list(aenderungen[0].keys()) if aenderungen else ["date"], aenderungen)
    return list(DATEIEN)
