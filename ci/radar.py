"""Competitor radar: find new companies in the news, rate them and monitor them automatically if the threat is high.

Each run:
1. The AI reads market and competitor articles and names companies that are not monitored yet,
   with a threat of 1–5, keywords and a reason.
2. The program itself counts in how many articles the name appears (across all runs).
3. If a company is a competitor with threat >= min_threat and is mentioned often enough, it is added to
   data/auto_wettbewerber.json. The official website comes from Wikidata.
   From the next run on, its website and news are captured like those of all other companies.
To exclude a company: add its name under radar.exclude in config/competitors.yaml.
"""
import datetime as dt
import hashlib
import json
import re
from urllib.parse import quote, urlparse

from . import keywords, ki
from .pfade import DATEN, PROMPTS, lies_json, schreib_json
from .sammeln import SITZUNG

AUTO = DATEN / "auto_wettbewerber.json"
RADAR = DATEN / "radar.json"
ARTEN = ("wettbewerber", "partner", "kunde", "investor", "sonstiges")


def norm(name):
    name = re.sub(r"\b(gmbh|ag|inc|corp|corporation|ltd|llc|se|sa|co|company|group|systems?|software|technologies|technology)\b\.?", "", name.lower())
    return re.sub(r"[^a-z0-9äöü]", "", name)


def einstellungen(cfg):
    r = cfg.get("radar") or {}
    return {"aktiv": r.get("aktiv", True), "automatisch": r.get("automatisch_hinzufuegen", True), "min_gefahr": r.get("min_gefahr", 4),
            "min_erwaehnungen": r.get("min_erwaehnungen", 2), "max_automatisch": r.get("max_automatisch", 6),
            "ausschliessen": [norm(n) for n in (r.get("ausschliessen") or [])]}


def auto_wettbewerber(cfg):
    """Automatically added companies (for __main__), without excluded ones."""
    aus = einstellungen(cfg)["ausschliessen"]
    bekannt = {norm(w["name"]) for w in cfg["wettbewerber"]}
    return [w for w in lies_json(AUTO, []) if norm(w["name"]) not in aus and norm(w["name"]) not in bekannt]


def website(name):
    """Official website from Wikidata (property P856). Empty if nothing suitable is found."""
    try:
        treffer = SITZUNG.get("https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&type=item&limit=5&search="
                              + quote(name), timeout=20).json().get("search", [])
        for t in treffer[:5]:
            ent = SITZUNG.get(f"https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=claims&ids={t['id']}", timeout=20).json()
            for c in ent["entities"][t["id"]].get("claims", {}).get("P856", []):
                url = c["mainsnak"].get("datavalue", {}).get("value", "")
                host = urlparse(url).netloc.lower()
                # plausible: part of the name (at least 4 characters) is in the domain
                if url and any(len(tl) >= 4 and tl in host for tl in re.findall(r"[a-z0-9]+", name.lower())):
                    return url
    except Exception:
        pass
    return ""


def pruefen(cfg, nachrichten, cache, mit_ki, protokoll=print):
    e = einstellungen(cfg)
    heute = dt.date.today().isoformat()
    radar = lies_json(RADAR, {}) or {}
    if not e["aktiv"]:
        return {"modus": "aus", "kandidaten": list(radar.values()), "aufgenommen": []}
    bekannte = [w["name"] for w in cfg["wettbewerber"]] + [x for w in cfg["wettbewerber"] for x in (w.get("aliase") or [])]
    artikel = []
    for name, n in nachrichten.items():
        artikel += [a for a in n["artikel"] if a.get("herkunft") != "Website"]
    artikel = sorted({a["titel"]: a for a in artikel}.values(), key=lambda a: a.get("datum") or "", reverse=True)[:150]
    alle_texte = [(a["titel"] + " " + a.get("auszug", "")).lower() for a in artikel]

    neu_gefunden = []
    if mit_ki and artikel:
        vorlage = (PROMPTS / "find_competitors.md").read_text(encoding="utf-8")
        zeilen = "\n".join(f"{i} | {a.get('datum') or '?'} | {a.get('quelle', '')} | {a.get('region', '')} | {a['titel']}"
                           + (f" | {a['auszug'][:200]}" if a.get("auszug") else "") for i, a in enumerate(artikel))
        gesperrt = bekannte + list((cfg.get("radar") or {}).get("ausschliessen") or [])
        vorlage = vorlage.replace("{not_target_markets}", ", ".join((cfg.get("radar") or {}).get("nicht_zielmarkt") or []) or "–")
        k = "radar|" + hashlib.sha256((zeilen + vorlage + ",".join(gesperrt) + ki.konfiguration()["modell"]).encode()).hexdigest()[:20]
        antwort = cache.get(k)
        if antwort is None:
            try:
                antwort = ki.fragen(vorlage.replace("{known}", ", ".join(gesperrt)).replace("{articles}", zeilen))
                cache[k] = antwort
                protokoll(f"   AI ✓ competitor radar ({len(antwort.get('kandidaten') or [])} candidates)")
            except Exception as ex:
                protokoll(f"   AI ! competitor radar: {ex}")
                antwort = {}
        bekannt_norm = {norm(b) for b in gesperrt}
        for c in (antwort.get("kandidaten") or [])[:12]:
            if not isinstance(c, dict) or not c.get("name") or norm(c["name"]) in bekannt_norm or len(norm(c["name"])) < 3:
                continue
            try:
                gefahr = max(1, min(5, int(c.get("gefahr", 1))))
            except (TypeError, ValueError):
                gefahr = 1
            quellen = []
            for i in c.get("artikel") or []:
                if isinstance(i, int) and 0 <= i < len(artikel):
                    a = artikel[i]; quellen.append({"titel": a["titel"], "link": a["link"], "datum": a.get("datum", ""), "quelle": a.get("quelle", "")})
            neu_gefunden.append({"name": str(c["name"])[:80], "art": c.get("art") if c.get("art") in ARTEN else "sonstiges",
                                 "region": c.get("region") if c.get("region") in ("EU", "USA", "andere") else "andere", "gefahr": gefahr,
                                 "produkt": str(c.get("produkt", ""))[:150], "begruendung": str(c.get("begruendung", ""))[:400],
                                 "schlagwoerter": [str(s)[:60] for s in (c.get("schlagwoerter") or [])][:6], "quellen": quellen[:5]})

    # add to the radar archive and count mentions
    for c in neu_gefunden:
        k = norm(c["name"])
        alt = radar.get(k, {})
        laeufe = alt.get("laeufe", 0) + (1 if alt.get("zuletzt") != heute else 0)
        radar[k] = {**alt, **c, "erstmals": alt.get("erstmals", heute), "zuletzt": heute, "laeufe": laeufe or 1,
                    "quellen": (c["quellen"] + [q for q in alt.get("quellen", []) if q not in c["quellen"]])[:6],
                    "status": alt.get("status", "beobachtet")}
    negative = (cfg.get("keywords") or {}).get("negativ", []) if keywords.filter_einstellungen(cfg)["radar"] else []
    ignorieren = keywords.filter_einstellungen(cfg)["ignorieren"]
    for k, c in radar.items():
        treffer = sum(1 for t in alle_texte if c["name"].lower() in t)
        c["erwaehnungen"] = max(c.get("erwaehnungen", 0), treffer)
        if k in e["ausschliessen"]:
            c["status"] = "ausgeschlossen"
        elif c.get("status") != "aufgenommen":
            # Threedy's negative keywords: company name or product matches a topic Threedy does not pursue
            neg = (keywords.negativ_treffer(c["name"], negative, ignorieren)
                   or keywords.negativ_treffer(c.get("produkt", ""), negative, ignorieren, nur_mehrteilig=True)) if negative else None
            if neg:
                c["status"], c["negativ"] = "ausgeschlossen", neg
            elif c.get("negativ"):   # keyword was removed from the list
                c["status"] = "beobachtet"; c.pop("negativ")

    # add automatically
    auto = lies_json(AUTO, []) or []
    aufgenommen = []
    if e["automatisch"]:
        for k, c in sorted(radar.items(), key=lambda kv: (-kv[1]["gefahr"], -kv[1]["erwaehnungen"])):
            if len(auto) >= e["max_automatisch"]:
                break
            if (c["status"] == "beobachtet" and c["art"] == "wettbewerber" and c["gefahr"] >= e["min_gefahr"]
                    and c["erwaehnungen"] >= e["min_erwaehnungen"] and k not in {norm(a["name"]) for a in auto}):
                start = website(c["name"])
                auto.append({"name": c["name"], "region": "EU" if c["region"] == "EU" else "USA", "start": start, "sitemap": bool(start),
                             "news": [f'"{c["name"]}"'], "automatisch": True, "aufgenommen": heute,
                             "grund": f"Threat {c['gefahr']}/5, {c['erwaehnungen']} mentions: {c['begruendung']}"})
                c["status"] = "aufgenommen"; c["website"] = start
                aufgenommen.append(c["name"])
                protokoll(f"   Radar: {c['name']} added automatically (threat {c['gefahr']}/5, website: {start or 'not found, news only'})")
        schreib_json(AUTO, auto)
    schreib_json(RADAR, radar)
    kandidaten = sorted(radar.values(), key=lambda c: (c["status"] == "ausgeschlossen", -c["gefahr"], -c["erwaehnungen"]))
    return {"modus": "AI" if mit_ki else "off (no AI key)", "kandidaten": kandidaten, "aufgenommen": aufgenommen,
            "regeln": {k: e[k] for k in ("min_gefahr", "min_erwaehnungen", "max_automatisch", "automatisch")}}
