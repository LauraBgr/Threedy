"""Threedy's own keywords from Google Ads: branded, solution, competitor and negative keywords.

- `python -m ci keywords <report.xlsx> ...` reads the Google Ads exports and writes config/keywords.yaml
  (the group is recognised from the file name: branded, solution, competitor, negative).
- Coverage: do Threedy's target keywords appear on the pages of Threedy and of the competitors?
- Competitor keywords are matched to the monitored companies via name and `aliases`.
- Negative keywords filter market news and radar candidates (topics Threedy does not want to be found for).
"""
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import yaml

from .pfade import KEYWORDS, KEYWORD_KEYS, uebersetzen

GRUPPEN = {"marke": "branded", "loesungen": "solution", "wettbewerber": "competitor", "negativ": "negative"}
STATUS_RANG = {"eligible": 0, "limited": 1, "not eligible": 2, "paused": 3}


# ---------- Normalising and searching ----------

def norm(kw):
    """'[+autodesk +viewer]' -> 'autodesk viewer'"""
    kw = re.sub(r'[\[\]"]', " ", str(kw).lower())
    kw = re.sub(r"(^|\s)\+", r"\1", kw)
    return re.sub(r"\s+", " ", kw).strip()


def _muster(phrase):
    worte = phrase.split()
    return re.compile(r"(?<![a-z0-9äöü])" + r"[\s\-]*".join(re.escape(w) for w in worte) + r"(?![a-z0-9äöü])")


_cache = {}


def enthaelt(text, phrase):
    """Phrase as whole words in the text (space/hyphen does not matter: 'web based' = 'web-based')."""
    if phrase not in _cache:
        _cache[phrase] = _muster(phrase)
    return bool(_cache[phrase].search(text))


def negativ_treffer(text, negative, ignorieren=(), nur_mehrteilig=False):
    """First negative keyword that matches the text (or None).
    exact = the whole text, phrase = the word sequence, broad = all words anywhere in the text.
    nur_mehrteilig: skip single words like 'architecture' (for product descriptions)."""
    t = norm(text)
    if not t:
        return None
    for n in negative:
        k = n["keyword"]
        if k in ignorieren or (nur_mehrteilig and " " not in k):
            continue
        typ = n.get("typ", "phrase")
        if ("exact" in typ and t == k) or ("phrase" in typ and enthaelt(t, k)) or ("broad" in typ and all(enthaelt(t, w) for w in k.split())):
            return k
    return None


# ---------- Loading ----------

def laden():
    try:
        daten = uebersetzen(yaml.safe_load(KEYWORDS.read_text(encoding="utf-8")) or {}, KEYWORD_KEYS)   # English keys -> internal
    except FileNotFoundError:
        return {}
    daten["stand"] = str(daten.get("stand") or "")
    for g in GRUPPEN:
        daten[g] = [dict(e, keyword=norm(e["keyword"])) for e in (daten.get(g) or []) if e and e.get("keyword")]
    return daten


def filter_einstellungen(cfg):
    f = cfg.get("negativ_filter") or {}
    return {"markt_news": f.get("markt_news", True), "radar": f.get("radar", True),
            "ignorieren": {norm(x) for x in (f.get("ignorieren") or [])}}


# ---------- Coverage and matching ----------

def auswerten(cfg, firmen, texte, nachrichten):
    kw = cfg.get("keywords") or {}
    if not any(kw.get(g) for g in GRUPPEN):
        return {"aktiv": False}
    ref = next((f for f in firmen.values() if f["referenz"]), None)
    andere = [f for f in firmen.values() if not f["referenz"] and f["seiten"]]
    news_texte = [norm(a["titel"] + " " + a.get("auszug", "")) for n in nachrichten.values() for a in n["artikel"]]

    ziele = []
    for gruppe in ("loesungen", "marke"):
        for e in kw.get(gruppe, []):
            k = e["keyword"]
            nutzer = [f for f in andere if enthaelt(texte.get(f["name"], ""), k)]
            if gruppe == "marke":   # search the slogan without the brand name: "threedy 3d for every team" -> "3d for every team"
                ohne_marke = re.sub(r"^(threedy|instant3dhub)\s+", "", k)
                k_seite = ohne_marke if len(ohne_marke.split()) >= 2 else k
            else:
                k_seite = k
            threedy = bool(ref and enthaelt(texte.get(ref["name"], ""), k_seite))
            # weaker: all words appear, but not as one phrase
            alle_worte = lambda t: all(enthaelt(t, w) for w in k.split())
            woerter = [f["name"] for f in andere if f not in nutzer and alle_worte(texte.get(f["name"], ""))]
            threedy_woerter = bool(ref and not threedy and all(enthaelt(texte.get(ref["name"], ""), w) for w in k_seite.split()))
            if gruppe == "marke":
                status = "staerke" if threedy else "offen"
            elif not threedy:
                status = "luecke" if nutzer else "offen"
            else:
                status = "staerke" if len(nutzer) <= 1 else "gleichauf"
            ziele.append({"gruppe": gruppe, "keyword": k, "typ": e.get("typ", ""), "status_ads": e.get("status", ""),
                          "impressionen": e.get("impressionen", 0), "klicks": e.get("klicks", 0), "threedy": threedy, "status": status,
                          "threedy_woerter": threedy_woerter, "nur_woerter": woerter,
                          "firmen": [f["name"] for f in nutzer], "eu": [f["name"] for f in nutzer if f["region"] == "EU"],
                          "usa": [f["name"] for f in nutzer if f["region"] == "USA"],
                          "news": sum(1 for t in news_texte if enthaelt(t, k))})
    reihenfolge = {"luecke": 0, "offen": 1, "gleichauf": 2, "staerke": 3}
    ziele.sort(key=lambda z: (z["gruppe"] != "loesungen", reihenfolge[z["status"]], -z["impressionen"], z["keyword"]))

    # match competitor keywords to the monitored companies
    namen = {f["name"]: [norm(a) for a in [f["name"]] + list(next((w.get("aliase") or [] for w in cfg["wettbewerber"] if w["name"] == f["name"]), []))]
             for f in firmen.values() if not f["referenz"]}
    zuordnung = {n: {"firma": n, "region": firmen[n]["region"], "keywords": [], "impressionen": 0, "klicks": 0} for n in namen}
    ohne = []
    for e in kw.get("wettbewerber", []):
        k = e["keyword"]
        treffer = [n for n, al in namen.items() if any(a and (enthaelt(k, a) or k == a.replace(" ", "")) for a in al)]
        for n in treffer:
            z = zuordnung[n]
            z["keywords"].append(k); z["impressionen"] += e.get("impressionen", 0); z["klicks"] += e.get("klicks", 0)
        if not treffer:
            ohne.append({"keyword": k, "impressionen": e.get("impressionen", 0), "klicks": e.get("klicks", 0), "status_ads": e.get("status", "")})
    ohne.sort(key=lambda z: (-z["impressionen"], z["keyword"]))
    zugeordnet = sorted(zuordnung.values(), key=lambda z: (-len(z["keywords"]), -z["impressionen"]))

    neg = kw.get("negativ", [])
    return {"aktiv": True, "stand": kw.get("stand", ""), "ziele": ziele, "wettbewerber": zugeordnet, "ohne_zuordnung": ohne[:60],
            "anzahl": {g: len(kw.get(g, [])) for g in GRUPPEN}, "anzahl_ohne_zuordnung": len(ohne),
            "negativ_beispiele": [n["keyword"] for n in neg[:40]]}


# ---------- Import from Google Ads exports (.xlsx) ----------

def _xlsx_zeilen(pfad):
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(pfad)
    texte = []
    if "xl/sharedStrings.xml" in z.namelist():
        texte = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si")]
    blatt = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))[0]
    for row in ET.fromstring(z.read(blatt)).iter(ns + "row"):
        zeile = {}
        for c in row.iter(ns + "c"):
            spalte = re.sub(r"\d", "", c.get("r", ""))
            v = c.find(ns + "v")
            if c.get("t") == "s" and v is not None:
                wert = texte[int(v.text)]
            elif c.get("t") == "inlineStr":
                wert = "".join(t.text or "" for t in c.iter(ns + "t"))
            else:
                wert = v.text if v is not None else ""
            zeile[spalte] = wert
        yield zeile


def _zahl(x):
    try:
        return int(float(str(x).replace(",", "")))
    except ValueError:
        return 0


def bericht_lesen(pfad):
    kopf, eintraege = None, {}
    for zeile in _xlsx_zeilen(pfad):
        werte = {k: (v or "").strip() for k, v in zeile.items()}
        if kopf is None:
            if any(v.lower() in ("keyword", "keyword_text") for v in werte.values()):
                kopf = {v.lower(): k for k, v in werte.items()}
            continue
        g = lambda *namen: next((werte.get(kopf[n], "") for n in namen if n in kopf), "")
        roh = g("keyword", "keyword_text")
        if not roh or roh.lower().startswith("total"):
            continue
        k = norm(roh)
        typ = g("match type", "match_type").lower().replace(" match", "")
        e = eintraege.setdefault(k, {"keyword": k, "typ": [], "status": "", "impressionen": 0, "klicks": 0})
        if typ and typ not in e["typ"]:
            e["typ"].append(typ)
        status = g("status")
        if status and (not e["status"] or STATUS_RANG.get(status.lower(), 9) < STATUS_RANG.get(e["status"].lower(), 9)):
            e["status"] = status
        e["impressionen"] += _zahl(g("impr.", "impressions"))
        e["klicks"] += _zahl(g("clicks"))
    return list(eintraege.values())


def gruppe_aus_dateiname(name):
    n = name.lower()
    for g, wort in GRUPPEN.items():
        if wort in n:
            return g
    return None


def importieren(dateien):
    daten = {"stand": dt.date.today().isoformat(), "quellen": [], **{g: [] for g in GRUPPEN}}
    for d in dateien:
        g = gruppe_aus_dateiname(Path(d).name)
        if not g:
            sys.exit(f"Group not recognised: {d} (the file name must contain branded, solution, competitor or negative)")
        eintraege = bericht_lesen(d)
        daten[g] += eintraege
        daten["quellen"].append(Path(d).name)
        print(f"{Path(d).name}: {len(eintraege)} Keywords → {g}")
    zeilen = [
        "# Threedy's keywords from Google Ads. Generated with: python -m ci keywords <reports.xlsx>",
        '# Editing by hand is fine: one line = one keyword. The next import rewrites the whole file.',
        '#',
        '# branded:     keywords for the Threedy brand only (slogans, spelling variants)',
        "# solution:    keywords for Threedy's solutions – the dashboard checks who uses them on their pages",
        '# competitor:  keywords about competitors – matched to the monitored companies via name and aliases',
        '# negative:    keywords Threedy does NOT want to be found for – they filter market news and the radar',
        '# match_type:  exact = exactly this term, phrase = this word sequence, broad = all words anywhere',
        f"updated: \"{daten['stand']}\"",
        f"sources: {json.dumps(daten['quellen'], ensure_ascii=False)}",
    ]
    for g in GRUPPEN:
        zeilen.append(f"\n{GRUPPEN[g]}:" + ("" if daten[g] else " []"))
        for e in daten[g]:
            teile = [f"keyword: {json.dumps(e['keyword'], ensure_ascii=False)}", f"match_type: {json.dumps(', '.join(e['typ']) or 'phrase')}"]
            if g != "negativ":
                teile += [f"status: {json.dumps(e['status'])}", f"impressions: {e['impressionen']}", f"clicks: {e['klicks']}"]
            zeilen.append("  - {" + ", ".join(teile) + "}")
    KEYWORDS.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"Written: {KEYWORDS}")
