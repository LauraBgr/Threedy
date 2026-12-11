"""Collect and analyze news and press releases.

Sources (all freely accessible, no key needed):
- Google News RSS (EU: German/Germany, USA: English/USA)
- Bing News RSS (the same two markets)
- the companies' own press, news and blog pages (via the sitemap, robots.txt is respected)

Articles are archived per company: known articles are kept, new ones are marked.
"""
import datetime as dt
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import parse_qs, quote_plus, urlparse

from bs4 import BeautifulSoup

from . import keywords, ki
from .pfade import DATEN, PROMPTS, lies_json, schreib_json, slug
from .sammeln import SITZUNG, abrufen, sitemap_eintraege

MAERKTE = (  # region, Google parameters, Bing parameters
    ("EU", "hl=de&gl=DE&ceid=DE:de", "setlang=de-DE&cc=DE"),
    ("USA", "hl=en-US&gl=US&ceid=US:en", "setlang=en-US&cc=US"),
)
PRESSE_PFAD = re.compile(r"/(news|newsroom|press|presse|pressemitteilung|press-release|blog|aktuelles|stories|insights)(/|-|$)", re.I)
_letzter = {}


def _pause(host, sekunden=1.0):
    warten = sekunden - (time.time() - _letzter.get(host, 0))
    if warten > 0:
        time.sleep(warten)
    _letzter[host] = time.time()


def _text(html):
    return re.sub(r"\s+", " ", unescape(BeautifulSoup(html or "", "html.parser").get_text(" "))).strip()


def _datum(s):
    try:
        return parsedate_to_datetime(s).date().isoformat()
    except Exception:
        return ""


def _schluessel(titel):
    return re.sub(r"[^a-z0-9äöü]", "", titel.lower())[:70]


PAUSE_JE_DIENST = {"news.google.com": 4.0}   # Google News throttles fast sequences (429), so go slower
WIEDERHOLEN_NACH = (30, 90, 180)              # seconds to wait before the 2nd, 3rd and 4th attempt
_gedrosselt = {}                              # service -> number of queries that failed despite retrying


def _rss(url):
    """Fetch an RSS feed. On 429/503 (too many requests) wait and retry, as the service asks."""
    host = urlparse(url).netloc
    versuche = WIEDERHOLEN_NACH if _gedrosselt.get(host, 0) < 3 else ()   # after 3 failures, stop waiting long
    for i in range(len(versuche) + 1):
        _pause(host, PAUSE_JE_DIENST.get(host, 1.0))
        r = SITZUNG.get(url, timeout=20)
        if r.status_code in (429, 503) and i < len(versuche):
            angabe = r.headers.get("Retry-After", "")
            warten = min(int(angabe), 300) if angabe.isdigit() else versuche[i]
            time.sleep(warten)
            continue
        if r.status_code in (429, 503):
            _gedrosselt[host] = _gedrosselt.get(host, 0) + 1
        r.raise_for_status()
        _gedrosselt[host] = 0
        return ET.fromstring(r.content)


def google_news(suche, region, param):
    url = f"https://news.google.com/rss/search?q={quote_plus(suche)}&{param}"
    out = []
    for item in _rss(url).iter("item"):
        quelle = item.findtext("source") or ""
        titel = (item.findtext("title") or "").strip()
        if quelle and titel.endswith(" - " + quelle):
            titel = titel[: -len(quelle) - 3]
        auszug = _text(item.findtext("description"))
        if auszug.startswith(titel[:40]):     # Google usually only returns title + source as the description
            auszug = ""
        out.append({"titel": titel, "link": item.findtext("link") or "", "quelle": quelle, "datum": _datum(item.findtext("pubDate")),
                    "auszug": auszug[:400], "region": region, "herkunft": "Google News", "suche": suche})
    return out


def bing_news(suche, region, param):
    url = f"https://www.bing.com/news/search?q={quote_plus(suche)}&format=rss&{param}"
    out = []
    for item in _rss(url).iter("item"):
        link = item.findtext("link") or ""
        ziel = parse_qs(urlparse(link).query).get("url")
        quelle = next((c.text for c in item if c.tag.lower().endswith("source") and c.text), "")
        out.append({"titel": (item.findtext("title") or "").strip(), "link": ziel[0] if ziel else link, "quelle": quelle or urlparse(ziel[0] if ziel else link).netloc,
                    "datum": _datum(item.findtext("pubDate")), "auszug": _text(item.findtext("description"))[:400],
                    "region": region, "herkunft": "Bing News", "suche": suche})
    return out


def _buendeln(begriffe, max_laenge=180):
    """["a", "b c", "d"] -> ["(a) OR (b c) OR (d)"], in chunks of at most max_laenge characters."""
    gruppen, aktuell = [], []
    for b in begriffe:
        if aktuell and len(" OR ".join(aktuell + [f"({b})"])) > max_laenge:
            gruppen.append(aktuell)
            aktuell = []
        aktuell.append(f"({b})")
    if aktuell:
        gruppen.append(aktuell)
    return [g[0][1:-1] if len(g) == 1 else " OR ".join(g) for g in gruppen]


def suchen(begriffe, max_alter_tage, protokoll=print):
    """Search all terms in all sources and markets, merge duplicate articles."""
    grenze = (dt.date.today() - dt.timedelta(days=max_alter_tage)).isoformat()
    gefunden, fehler = [], []
    auftraege = [("Bing News", bing_news, s) for s in begriffe]
    # Google: combine a company's terms into one OR search; saves about two thirds of the requests (fewer 429s)
    auftraege += [("Google News", google_news, s) for s in _buendeln(begriffe)]
    for quelle, f, suche in auftraege:
        for region, g_param, b_param in MAERKTE:
            try:
                gefunden += f(suche, region, g_param if f is google_news else b_param)
            except Exception as ex:
                fehler.append(f"{quelle} {region} '{suche}': {str(ex)[:80]}")
    eindeutig = {}
    for a in sorted(gefunden, key=lambda a: (bool(a["auszug"]), a["datum"]), reverse=True):   # prefer entries with an excerpt
        if not a["titel"] or (a["datum"] and a["datum"] < grenze):
            continue
        eindeutig.setdefault(_schluessel(a["titel"]), a)
    if fehler:
        protokoll(f"   ! {len(fehler)} news queries failed, e.g. {fehler[0]}")
    return list(eindeutig.values()), fehler


def eigene_meldungen(start, pause, maximal=6):
    """Newest press, news and blog pages from the company itself (title, description, date)."""
    eintraege = [(u, m) for u, m in sitemap_eintraege(start, pause) if PRESSE_PFAD.search(urlparse(u).path) and urlparse(u).path.rstrip("/").count("/") >= 2]
    eintraege.sort(key=lambda x: x[1] or "", reverse=True)
    out = []
    for url, lastmod in eintraege[: maximal * 2]:
        if len(out) >= maximal:
            break
        try:
            soup = BeautifulSoup(abrufen(url, pause).text, "html.parser")
        except Exception:
            continue
        meta = lambda **k: (soup.find("meta", attrs=k) or {}).get("content", "") if soup.find("meta", attrs=k) else ""
        titel = meta(property="og:title") or (soup.title.get_text(strip=True) if soup.title else "")
        datum = (meta(property="article:published_time") or lastmod or "")[:10]
        out.append({"titel": titel[:200], "link": url, "quelle": "own website", "datum": datum,
                    "auszug": (meta(name="description") or meta(property="og:description"))[:400], "herkunft": "Website", "region": ""})
    return out


def archivieren(datei, neu, heute, behalten=80):
    """Merge with the existing archive; newly found articles get 'erstmals' (first seen) = today."""
    bisher = lies_json(datei, {}) or {}
    alt = {_schluessel(a["titel"]): a for a in bisher.get("artikel", [])}
    for a in alt.values():   # archives from older versions have no first-seen date yet
        a.setdefault("erstmals", bisher.get("abgerufen") or a.get("datum") or heute)
    for a in neu:
        k = _schluessel(a["titel"])
        a["erstmals"] = alt[k].get("erstmals", heute) if k in alt else heute
        alt[k] = a
    artikel = sorted(alt.values(), key=lambda a: a.get("datum") or a["erstmals"], reverse=True)[:behalten]
    return artikel


def sammeln(cfg, protokoll=print):
    """News for all companies and the market. Called by sammeln.sammeln()."""
    e = cfg["einstellungen"]
    heute = dt.date.today().isoformat()
    alter, maximal = e.get("news_max_alter_tage", 730), e.get("max_news_pro_firma", 40)
    ziele = [(w["name"], w.get("news"), w) for w in cfg["wettbewerber"]]
    markt = (cfg.get("markt") or {}).get("news")
    if markt:
        ziele.append(("_markt", markt, None))
    fehler = []
    for name, begriffe, w in ziele:
        begriffe = [begriffe] if isinstance(begriffe, str) else (begriffe or [])
        artikel, f = suchen(begriffe, alter, protokoll) if begriffe else ([], [])
        fehler += [{"firma": name, "url": "News", "fehler": x} for x in f[:3]]
        presse = []
        if w and w.get("sitemap"):
            try:
                presse = eigene_meldungen(w["start"], e["pause_sekunden"], e.get("max_eigene_meldungen", 6))
            except Exception as ex:
                fehler.append({"firma": name, "url": w["start"], "fehler": f"Press pages: {str(ex)[:120]}"})
        datei = DATEN / "news" / f"{slug(name)}.json"
        alle = archivieren(datei, artikel[:maximal] + presse, heute)
        neu = sum(1 for a in alle if a["erstmals"] == heute)
        schreib_json(datei, {"firma": name, "abgerufen": heute, "artikel": alle})
        protokoll(f"   News {name if name != '_markt' else 'market'}: {len(artikel)} articles, {len(presse)} own press items, {neu} new")
    return fehler


# ---------- Analysis ----------

EREIGNIS_ARTEN = ["produkt", "partnerschaft", "kunde", "finanzierung", "uebernahme", "personal", "event", "studie", "sonstiges"]


def _bereinigen(a, themen):
    def liste(x, n):
        return [str(v).strip() for v in (x or []) if str(v).strip()][:n] if isinstance(x, list) else []
    ereignisse = []
    for ev in (a.get("ereignisse") or [])[:10]:
        if isinstance(ev, dict) and ev.get("beschreibung"):
            ereignisse.append({"datum": str(ev.get("datum", ""))[:10], "art": ev.get("art") if ev.get("art") in EREIGNIS_ARTEN else "sonstiges",
                               "beschreibung": str(ev["beschreibung"])[:300], "quelle": str(ev.get("quelle", ""))[:80]})
    return {"einordnung": str(a.get("einordnung", ""))[:800], "ereignisse": ereignisse,
            "themen": [t for t in liste(a.get("themen"), 20) if t in themen],
            "botschaften": liste(a.get("botschaften"), 6), "keywords": [k.lower() for k in liste(a.get("keywords"), 12)]}


def _ersatz(artikel, themen_muster):
    text = " ".join(a["titel"] + " " + a.get("auszug", "") for a in artikel).lower()
    return {"einordnung": "", "ereignisse": [], "botschaften": [], "keywords": [],
            "themen": [t for t, m in themen_muster.items() if len(re.findall(m, text)) >= 2]}


def auswerten(cfg, cache, themen, themen_muster, mit_ki, protokoll=print):
    """Returns {company name: {'artikel': [...], 'analyse': {...}}}, including '_markt' (market)."""
    vorlage = (PROMPTS / "analyze_news.md").read_text(encoding="utf-8")
    pv = hashlib.sha256(vorlage.encode()).hexdigest()[:8]
    heute = dt.date.today().isoformat()
    namen = [(w["name"], w["region"]) for w in cfg["wettbewerber"]] + [("_markt", "EU und USA")]
    negative = (cfg.get("keywords") or {}).get("negativ", [])
    nf = keywords.filter_einstellungen(cfg)
    ergebnis = {}
    for name, region in namen:
        artikel = (lies_json(DATEN / "news" / f"{slug(name)}.json", {}) or {}).get("artikel", [])
        gefiltert = []
        if name == "_markt" and negative and nf["markt_news"]:   # topics Threedy does not want to be found for
            behalten = []
            for a in artikel:
                treffer = keywords.negativ_treffer(a["titel"], negative, nf["ignorieren"])
                (gefiltert if treffer else behalten).append(dict(a, negativ=treffer) if treffer else a)
            artikel = behalten
        for a in artikel:
            a["neu"] = a.get("erstmals") == heute
        auswahl = artikel[:35]
        analyse = None
        if auswahl and mit_ki:
            liste = "\n".join(f"- {a.get('datum') or '?'} | {a.get('quelle', '')} | {a.get('region') or 'own website'} | {a['titel']}"
                              + (f" | {a['auszug'][:250]}" if a.get("auszug") else "") for a in auswahl)
            k = "news|" + hashlib.sha256(liste.encode()).hexdigest()[:16] + f"|{ki.konfiguration()['modell']}|{pv}"
            analyse = cache.get(k)
            if analyse is None:
                gegenstand = "the market for industrial 3D visualization, CAD/PLM viewers and digital twins" if name == "_markt" else f"the company \"{name}\" (region: {region})"
                try:
                    analyse = _bereinigen(ki.fragen(vorlage.replace("{subject}", gegenstand).replace("{articles}", liste)), themen)
                    cache[k] = analyse
                    protokoll(f"   AI ✓ news {name if name != '_markt' else 'market'}")
                except Exception as ex:
                    protokoll(f"   AI ! news {name}: {ex} → fallback mode")
                    analyse = None
        if analyse is None:
            analyse = _ersatz(auswahl, themen_muster)
            analyse["ersatz"] = True
        ergebnis[name] = {"artikel": artikel, "analyse": analyse, "gefiltert": gefiltert}
    return ergebnis
