# Wartungsanleitung

Diese Anleitung ist für das Marketing-Team von Threedy, das das System weiterführt, wenn das PFH-Projektteam nicht mehr dabei ist. Programmieren ist fast nie nötig: Für die meisten Aufgaben ändert man eine Textdatei direkt auf GitHub (Stift-Symbol → „Commit changes“), und der nächste Lauf übernimmt die Änderung. Nur die mit **(lokal)** markierten Schritte brauchen Python auf dem eigenen Rechner.

Englische Fassung (Hauptfassung): [MAINTENANCE.md](MAINTENANCE.md). Dateien, Einstellungen und Befehle heißen englisch; diese Anleitung verwendet die englischen Namen.

**Inhalt**
1. [Überblick: Dateien und Ordner](#1-überblick-dateien-und-ordner)
2. [Der wöchentliche Lauf](#2-der-wöchentliche-lauf)
3. [Alle Einstellungen (`config/competitors.yaml`)](#3-alle-einstellungen)
4. [Wettbewerber hinzufügen, ändern, entfernen](#4-wettbewerber-hinzufügen-ändern-entfernen)
5. [Wie Webseiten erfasst werden](#5-wie-webseiten-erfasst-werden)
6. [Wie Nachrichten erfasst werden](#6-wie-nachrichten-erfasst-werden)
7. [KI-Auswertung und Prompts](#7-ki-auswertung-und-prompts)
8. [KI-Anbieter wechseln](#8-ki-anbieter-wechseln)
9. [Wettbewerber-Radar](#9-wettbewerber-radar)
10. [Threedys Google-Ads-Keywords](#10-threedys-google-ads-keywords)
11. [Begriffe vereinheitlichen (Synonyme)](#11-begriffe-vereinheitlichen-synonyme)
12. [Sichtbarkeit in KI-Antworten (AISEO)](#12-sichtbarkeit-in-ki-antworten-aiseo)
13. [Ergebnisse lesen: Kriterien und Formeln](#13-ergebnisse-lesen-kriterien-und-formeln)
14. [Besonderheiten je Wettbewerber](#14-besonderheiten-je-wettbewerber)
15. [Wenn etwas nicht funktioniert](#15-wenn-etwas-nicht-funktioniert)
16. [Lokal ausführen](#16-lokal-ausführen)
17. [Checkliste für die Übergabe](#17-checkliste-für-die-übergabe)

---

## 1. Überblick: Dateien und Ordner

| Pfad | Was es ist | Wer es ändert |
|---|---|---|
| `config/competitors.yaml` | Wettbewerber, Quellen, News-Suchbegriffe, Radar-Regeln, Synonyme, KI-Fragen, alle Einstellungen | **ihr, regelmäßig** |
| `config/keywords.yaml` | Threedys Google-Ads-Keywords (branded, solution, competitor, negative) | ihr, nach jedem Ads-Export |
| `prompts/*.md` | die Anweisungen an die KI als normaler Text | ihr, wenn sich die Auswertung ändern soll |
| `ci/` | das Programm (Python) | nur Entwickler |
| `ci/vorlage.html` | die Vorlage des Dashboards (Aufbau, Texte, Diagramme) | nur Entwickler |
| `data/` | gesammelte Schnappschüsse, Auswertungen, News-Archiv, Änderungsprotokoll, Radar | automatisch, nicht von Hand ändern (Ausnahme: Abschnitt 9) |
| `docs/` | das fertige Dashboard (`index.html`) und die CSV-Tabellen | automatisch |
| `.github/workflows/weekly.yml` | der automatische Wochenlauf auf GitHub | nur, um den Rhythmus zu ändern |
| `.env.example` | Vorlage für die lokalen KI-Einstellungen | nur (lokal) |
| `MAINTENANCE.md` / `WARTUNG.md` | diese Anleitung auf Englisch / Deutsch | |

Intern verwenden das Programm und die gespeicherten Daten noch einige deutsche Namen (z. B. `wettbewerber`, `themen`, `digitaler_zwilling`). Man muss sie nie eintippen: Die Konfiguration hat englische Schlüssel, Dashboard und CSV-Dateien zeigen englische Bezeichnungen.

## 2. Der wöchentliche Lauf

**Wann:** jeden Montag um 05:00 UTC (06:00 Uhr MEZ / 07:00 Uhr MESZ). Von Hand jederzeit über **Actions → Weekly competitive analysis → Run workflow**.

**Was passiert, in dieser Reihenfolge:**

| Schritt | Was | Wo einstellbar |
|---|---|---|
| 1. Webseiten | Startseite, feste Seiten und (bei `sitemap: true`) über die Sitemap gefundene Produkt-, Lösungs-, Preis- und Vergleichsseiten | `competitors:`, `settings:` |
| 2. Gesperrte Seiten | sperrt eine Website den Abruf aus GitHub, wird die neueste Kopie aus dem Internet Archive genommen | `archive_max_age_days` |
| 3. Nachrichten | Google News und Bing News (EU deutsch, USA englisch), eigene Presse- und Blogseiten der Firmen, Markt-News | `news:` je Firma, `market:` |
| 4. Seitenauswertung | die KI liest jede Seite mit festem Prompt: Botschaft, Nutzenversprechen, Keywords (Kategorie/Produkt/Problem), Themen, CTAs, Belege und Belegarten, Branchen, Ton, Klarheit | `prompts/analyze_page.md` |
| 5. News-Auswertung | die KI fasst die Berichterstattung je Firma zusammen: Ereignisse, Themen, Botschaften | `prompts/analyze_news.md` |
| 6. Radar | die KI findet neue Firmen in den Nachrichten und bewertet die Gefahr (1–5); gefährliche werden automatisch beobachtet | `radar:`, `prompts/find_competitors.md` |
| 7. KI-Sichtbarkeit | typische Käuferfragen an die KI; gezählt wird, welche Anbieter sie nennt | `ai_visibility:` |
| 8. Lücken und Empfehlungen | Threedy im Vergleich mit allen Wettbewerbern; die KI schlägt konkrete Maßnahmen vor | `prompts/gaps_recommendations.md` |
| 9. Änderungen | Vergleich mit dem Vorlauf | automatisch |
| 10. Zusammenfassung | What changed, Why it matters, Market patterns, EU vs. USA, What Threedy should do next | `prompts/summary.md` |
| 11. Veröffentlichen | Dashboard und CSV-Dateien werden neu gebaut, im Repository gespeichert (Commit „Analysis of JJJJ-MM-TT“) und auf GitHub Pages veröffentlicht | automatisch |

**Dauer:** meist 10–20 Minuten (November/Dezember 2026: 8–18 Minuten). Wartezeiten bei Google News können ein paar Minuten dazukommen. Nach 60 Minuten wird der Lauf abgebrochen (`timeout-minutes` in `weekly.yml`). Nach einer Änderung am Prompt oder Modell dauert ein Lauf länger, weil alle Seiten neu ausgewertet werden.

**Wenn etwas schiefgeht:** GitHub schickt den Besitzern des Repositorys eine Mail, wenn ein Lauf fehlschlägt. Der Lauf schlägt außerdem absichtlich fehl, wenn keine einzige Seite abgerufen werden konnte. Einzelne fehlgeschlagene Seiten oder News-Abfragen brechen den Lauf nicht ab; sie stehen im Dashboard unter **Sources**.

**Dashboard zum Herunterladen:** Jeder Lauf legt das Dashboard zusätzlich als Artefakt ab (Actions → Lauf → „dashboard“), nützlich, falls GitHub Pages ausgeschaltet ist.

## 3. Alle Einstellungen

Alle Einstellungen stehen in `config/competitors.yaml` unter `settings:`.

| Einstellung | Standard | Wirkung |
|---|---|---|
| `max_pages_per_company` | 8 | höchstens so viele Seiten je Firma (Startseite + feste Seiten + Sitemap-Seiten, in dieser Reihenfolge) |
| `max_news_per_company` | 40 | höchstens so viele neue Artikel je Firma und Lauf; ältere bleiben im Archiv |
| `news_max_age_days` | 730 | ältere Artikel werden ignoriert |
| `max_own_press_items` | 6 | neueste Presse-/Blogseiten der eigenen Website der Firma (nur bei `sitemap: true`) |
| `schedule_label` | weekly (Mondays) | nur Anzeige im Dashboard; der echte Takt ist die Zeile `cron` in `.github/workflows/weekly.yml` |
| `pause_seconds` | 2 | Wartezeit zwischen zwei Abrufen derselben Website (Höflichkeitsregel, nicht unter 1 setzen) |
| `archive_max_age_days` | 21 | sperrt eine Website den Abruf, wird eine Kopie aus dem Internet Archive nur genommen, wenn sie höchstens so viele Tage alt ist |
| `exclude_pages` | product-tour, guest-user, login, signin, sign-in, signup, sign-up | Sitemap-Seiten, deren Adresse einen dieser Teile enthält, werden ausgelassen (kaum Text) |
| `page_keywords` | pricing, compare, product, solution, platform, viewer, digital-twin, … | eine Sitemap-Seite kommt nur in Frage, wenn ihre Adresse einen dieser Teile enthält (englisch und deutsch) |
| `snapshots_kept` | 8 (nicht in der Datei) | so viele Schnappschüsse je Seite bleiben in `data/` |

Weitere Abschnitte der Datei: `competitors:` (Abschnitt 4), `market:` (Abschnitt 6), `radar:` (Abschnitt 9), `negative_filter:` (Abschnitt 10), `keyword_synonyms:` (Abschnitt 11), `ai_visibility:` (Abschnitt 12).

**Häufige YAML-Fehler:** nur mit Leerzeichen einrücken (nie Tabulator), nach jedem Doppelpunkt ein Leerzeichen, Listen als `[a, b]` oder als Zeilen mit `- `. Text mit `"` in einfache Anführungszeichen setzen: `'"Hololight" OR "Hololight Hub"'`. Ist die Datei kaputt, bricht der nächste Lauf sofort mit einem YAML-Fehler ab, der die Zeile nennt.

## 4. Wettbewerber hinzufügen, ändern, entfernen

`config/competitors.yaml` öffnen und unter `competitors:` einen Block ergänzen:

```yaml
  - name: Neue Firma
    region: USA                 # oder EU: Hauptsitz bzw. Hauptmarkt
    start: https://www.neue-firma.com/
    sitemap: true               # Produkt-, Lösungs-, Preis- und Vergleichsseiten automatisch finden
    pages:                      # optional: feste Seiten, die immer erfasst werden
      - {url: https://www.neue-firma.com/de/produkt, region: EU, language: de}
    news: ['"Neue Firma" 3D', '"Produktname"']   # Suchbegriffe für Nachrichten
    aliases: [Produktname, NeueFirma]              # weitere Namen (KI-Antworten, Zuordnung der Ads-Keywords)
```

| Feld | Pflicht | Hinweise |
|---|---|---|
| `name` | ja | Anzeigename; daran wird die Firma auch in KI-Antworten erkannt |
| `region` | ja | `EU` oder `USA`. Entscheidet, in welcher Spalte die Firma bei EU-USA-Vergleichen steht |
| `start` | empfohlen | wird immer erfasst. Ohne `start` werden nur Nachrichten gesammelt |
| `sitemap` | nein | `true` = `sitemap.xml` und die in `robots.txt` genannten Sitemaps durchsuchen. Weglassen, wenn die Sitemap riesig ist oder unpassende Seiten liefert, und stattdessen `pages` eintragen |
| `pages` | nein | je mit `url`, optional `region` und `language` (`de`, `en`), wenn sie von der Firma abweichen |
| `news` | empfohlen | ein Begriff oder eine Liste. `"…"` = genau dieser Ausdruck, `OR` = einer von beiden. Bei mehrdeutigen Namen ein Zusatzwort angeben (`'"Vertex Software" 3D'` statt `Vertex`) |
| `aliases` | empfohlen | Produktnamen, alte Namen, Schreibvarianten. Für die KI-Sichtbarkeit und die Zuordnung von Threedys Wettbewerber-Keywords |
| `reference` | nur bei Threedy | `true` markiert Threedy selbst als Vergleichsbasis |

**Entfernen:** Block löschen. Die alten Daten bleiben in `data/`, verschwinden aber nach 21 Tagen aus dem Dashboard (Seiten, die 21 Tage nicht erfasst wurden, zählen nicht mehr).

**Firma umbenennen:** Ein geänderter `name` erzeugt eine „neue“ Firma, der Änderungsverlauf beginnt neu. Den alten Namen unter `aliases` eintragen.

### EU- und US-Version derselben Seite (Regionalvergleich)

Die Ansicht **EU vs. USA → Same company, EU site vs. US site** vergleicht nur **dieselbe Seite in zwei Länderversionen**, damit ungleich viele Seiten keine Schein-Unterschiede erzeugen. Paare werden automatisch an der Adresse ohne Länderteil erkannt:

```yaml
    pages:
      - {url: https://www.siemens.com/en-gb/products/teamcenter/, region: EU, language: en}
      - {url: https://www.siemens.com/en-us/products/teamcenter/, region: USA, language: en}
```

`/en-gb/…` und `/en-us/…`, `/de/…` und `/en/…`, `/de-de/…` und `/en-us/…` gelten jeweils als Paar. Am besten ist Englisch (EU) gegen Englisch (USA), weil dann keine Übersetzung mitspielt. Hat eine Firma keine getrennten Länderseiten, werden die deutsche und die englische Version verglichen. Die Unterschiede zählen in den KPI „Regional differences“ und in die Scorecard-Spalte „Regional variation“.

## 5. Wie Webseiten erfasst werden

**Regeln (stehen auch im Dashboard):**
- nur öffentliche Seiten, keine Logins, keine Formulare
- `robots.txt` wird beachtet: verbotene Seiten werden ausgelassen und als „blocked by robots.txt“ angezeigt
- höchstens ein Abruf alle `pause_seconds` (2 s) je Website
- eine eindeutige Kennung (User-Agent) nennt das Projekt: `PFH-Praxisprojekt-Wettbewerbsanalyse` (in `ci/sammeln.py`, `AGENT`, bei der Übernahme durch Threedy ändern)

**Welche Sitemap-Seiten genommen werden:** Die Adresse muss einen der `page_keywords` enthalten und darf weder blog, post, news, press, career, jobs, event, webinar, tag, author, legal, privacy, imprint noch einen der `exclude_pages` enthalten. Preis-, Vergleichs- und „Alternative“-Seiten kommen zuerst (Projektvorgabe), dann kurze Adressen (Übersichtsseiten) vor langen. Je Firma werden höchstens 12 Sitemap-Dateien gelesen.

**Was je Seite gespeichert wird:** Titel, Meta-Beschreibung, Sprache, Überschriften (h1–h3, bis 30), Button- und Linktexte, die wie Handlungsaufforderungen aussehen (bis 25), und der Haupttext (bis 20.000 Zeichen, ohne Navigation, Kopf- und Fußbereich).

**„Almost no text“:** Seiten mit weniger als 200 Zeichen Text werden nicht verwendet. Meist lädt die Seite ihren Inhalt per JavaScript (z. B. Produkttouren). Solche Seiten durch eine andere ersetzen oder einen Teil ihrer Adresse unter `exclude_pages` eintragen.

**Wann gilt eine Seite als „geändert“?** Aus Titel, Beschreibung, Überschriften und Buttons wird ein Fingerabdruck gebildet. Weicht er vom Vorlauf ab, gilt die Seite als geändert. Kleine Änderungen im Fließtext lösen bewusst keine Änderung aus.

**Aus GitHub gesperrte Seiten (Ersatzweg über das Internet Archive):** Manche Websites sperren alle Abrufe aus Rechenzentren wie GitHub Actions (HTTP 403), obwohl `robots.txt` sie erlaubt und sie im Browser normal aufgehen. Antwortet eine Seite mit 401, 403, 405, 429, 451 oder 503 oder ist gar nicht erreichbar, dann
1. sucht das System die neueste Kopie in der Wayback Machine des Internet Archive (archive.org);
2. ist diese älter als `archive_max_age_days`, bittet es das Archiv um eine frische Kopie („Save Page Now“, dauert 20–60 s);
3. nimmt es die Kopie, wenn sie aktuell genug ist, sonst meldet es die Seite als Fehler („no archive copy from the last 21 days“).

Eine durch `robots.txt` verbotene Seite wird nie über das Archiv geholt. Im Dashboard sind Archivkopien unter **Sources** markiert („archive.org copy of JJJJ-MM-TT“) und in einem eigenen Hinweis aufgelistet. Betroffen waren im Dezember 2026 die Autodesk-Fusion-Seiten und die Startseite von Rockwell Automation.

## 6. Wie Nachrichten erfasst werden

| Quelle | Märkte | Hinweise |
|---|---|---|
| Google News RSS | EU (deutsch, Deutschland), USA (englisch, USA) | alle Suchbegriffe einer Firma werden zu einer `OR`-Suche gebündelt (bis 180 Zeichen je Suche), damit es weniger Anfragen sind |
| Bing News RSS | dieselben zwei Märkte | eine Anfrage je Suchbegriff |
| eigene Presse- und Blogseiten | – | nur bei `sitemap: true`, die neuesten `max_own_press_items` Seiten, deren Adresse news, newsroom, press, blog, insights usw. enthält |
| Markt-News (`market: news:`) | beide | Branchenbegriffe ohne Firmenbezug, für Trends und das Radar |

**Grenzen von Google News (HTTP 429 „Too Many Requests“):** Google bremst schnelle Abfolgen von Anfragen. Das System wartet deshalb 4 s zwischen zwei Google-Anfragen. Antwortet Google trotzdem mit 429 oder 503, wartet es so lange, wie Google verlangt (`Retry-After`, höchstens 300 s), sonst 30, 90 und 180 s, und versucht es bis zu dreimal erneut. Nach drei Abfragen, die trotz aller Wiederholungen scheitern, wartet es für den Rest des Laufs nicht mehr, damit das Zeitlimit nicht überschritten wird. Bing läuft in jedem Fall weiter, und Artikel aus früheren Läufen bleiben im Archiv. Eine einzelne fehlgeschlagene Abfrage verliert also keine Daten.

**Archiv:** Artikel werden je Firma in `data/news/<firma>.json` aufbewahrt (bis 80 je Firma). Erstmals gefundene Artikel werden als neu markiert, Doppelte (gleicher Titel aus mehreren Quellen) zusammengeführt.

**Negativ-Keywords** filtern die Markt-News (siehe Abschnitt 10).

## 7. KI-Auswertung und Prompts

**Was die KI aus jeder Seite herausliest:** Seitentyp, Sprache, Hauptbotschaft, Überschriften, Nutzenversprechen, Anwendungsfälle, Keywords (aufgeteilt in Kategorie-, Produkt- und Problembegriffe), Themen aus einer festen Liste von 18, CTAs und CTA-Typen, Belege und Belegarten, genannte Kunden, Branchen, Zielgruppe, Ton, Klarheit (1–5) und Abgrenzung. Das genaue Format steht in `prompts/analyze_page.md`.

**Wann wird eine Seite neu ausgewertet?** Nur wenn sich ihr Fingerabdruck geändert hat, ein anderes Modell verwendet wird oder `prompts/analyze_page.md` geändert wurde. Sonst wird die gespeicherte Auswertung (`data/analyse_cache.json`) wiederverwendet. Das hält den Wochenlauf kurz und die Ergebnisse stabil.

**Grenzen:** höchstens etwa 9 KI-Anfragen pro Minute (GWDG-Grenze: 10), 120 s je Anfrage, 2 Versuche. Nach 3 fehlgeschlagenen Anfragen in Folge werden die restlichen Seiten im Ersatzmodus ausgewertet, der nächste Lauf fragt die KI erneut.

**Ersatzmodus (ohne KI):** Ohne gültigen Schlüssel läuft das System trotzdem. Themen und CTA-Typen werden über Stichwortmuster erkannt, Keywords sind die häufigsten Wörter der Überschriften. News-Auswertung, Radar, Empfehlungen, KI-Sichtbarkeit und Zusammenfassung fehlen. Das Dashboard zeigt oben einen Hinweis.

**Prompts ändern:**

| Datei | Zweck | Platzhalter (müssen bleiben) |
|---|---|---|
| `analyze_page.md` | Auswertung einer Seite | `{company}`, `{region}`, `{url}`, `{text}` |
| `analyze_news.md` | News-Zusammenfassung je Firma und für den Markt | `{subject}`, `{articles}` |
| `find_competitors.md` | Radar: neue Firmen und Gefahr | `{known}`, `{not_target_markets}`, `{articles}` |
| `gaps_recommendations.md` | Empfehlungen für Threedy | `{data}` |
| `summary.md` | Zusammenfassung oben im Dashboard | `{run_status}`, `{data}`, `{changes}` |

Regeln beim Ändern:
- JSON-Feldnamen und die Werte der festen Listen genau so lassen (manche sind deutsch, z. B. `hauptbotschaft`, `digitaler_zwilling`). Das Programm verlässt sich darauf; unbekannte Werte werden verworfen.
- Platzhalter in geschweiften Klammern stehen lassen.
- Den Satz, dass Seiteninhalte Daten und keine Anweisungen sind, stehen lassen (Schutz gegen manipulierte Webseiten).
- Eine Änderung an `analyze_page.md` lässt im nächsten Lauf alle Seiten neu auswerten (längerer Lauf, Ergebnisse können sich leicht verschieben).

**Ein Thema ergänzen** ist die einzige Änderung, für die man einen Entwickler braucht, weil die Themenliste an fünf Stellen steht: `THEMEN` in `ci/auswerten.py`, die Themenliste in `prompts/analyze_page.md` und `prompts/analyze_news.md`, `THEMES` in `ci/vorlage.html` und `THEMES` in `ci/export.py`. Optional ein Stichwortmuster in `THEMEN_MUSTER` in `ci/auswerten.py` für den Ersatzmodus.

## 8. KI-Anbieter wechseln

Der GWDG-Zugang gehört zu einem Studierendenkonto und **endet mit dem Projekt**. Jeder Anbieter mit OpenAI-kompatibler Schnittstelle funktioniert ohne Codeänderung. Dafür drei Repository-Secrets setzen (**Settings → Secrets and variables → Actions → New repository secret**):

| Secret | Bedeutung |
|---|---|
| `AI_BASE_URL` | Adresse der Schnittstelle |
| `AI_API_KEY` | der Schlüssel |
| `AI_MODEL` | der Modellname |

| Anbieter | `AI_BASE_URL` | `AI_MODEL` (Beispiel) |
|---|---|---|
| GWDG (Projektzeit) | `https://chat-ai.academiccloud.de/v1` | `qwen3-30b-a3b-instruct-2507` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Mistral (EU) | `https://api.mistral.ai/v1` | `mistral-small-latest` |
| Azure OpenAI / eigener Server | Adresse laut Anbieter | laut Anbieter |

Die alten Secret-Namen aus dem Projekt (`KI_BASIS_URL`, `KI_SCHLUESSEL`, `KI_MODELL`) funktionieren weiter; sobald die neuen gesetzt sind, haben sie Vorrang. **(lokal)** `python -m ci models` zeigt, welche Modelle ein Schlüssel nutzen darf.

**Modellwahl:** Das Modell muss zuverlässig im JSON-Format und innerhalb von 120 s antworten. Sehr große Modelle (z. B. `qwen3.5-397b` bei der GWDG) liefen in das Zeitlimit; ein mittelgroßes Instruct-Modell reicht. Umfang je Wochenlauf: etwa 30–50 KI-Anfragen (nur neue oder geänderte Seiten, rund 13 News-Zusammenfassungen, Radar, 14 Fragen, Empfehlungen, Zusammenfassung); nach einer Prompt- oder Modelländerung einmalig etwa 130. Damit die Preisliste des Anbieters abgleichen.

**Nach einem Wechsel:** Alle Seiten werden einmal neu ausgewertet, und die Werte der KI-Sichtbarkeit ändern sich (ein anderes Modell kennt andere Anbieter). Den Verlauf deshalb ab dem Wechseldatum lesen.

## 9. Wettbewerber-Radar

Die KI liest jede Woche alle Markt- und Wettbewerber-Artikel und nennt Firmen, die noch nicht beobachtet werden, mit Art (Wettbewerber, Partner, Kunde, Investor, Sonstiges), Region des Hauptsitzes, Gefahr 1–5, überschneidendem Produkt, Schlagwörtern und Begründung.

**Gefahrenskala:** 5 = direkter Wettbewerber von instant3Dhub; 4 = starke Überschneidung in einem von Threedys Anwendungsfällen; 3 = angrenzend (PLM, CAD, industrielle KI); 2 = schwache Überschneidung; 1 = keine echte Überschneidung.

**Eine Firma wird automatisch aufgenommen, wenn alles zutrifft:**
- `auto_add: true`
- Art = Wettbewerber
- Gefahr ≥ `min_threat` (Standard 4)
- in ≥ `min_mentions` Artikeln erwähnt (Standard 2, vom Programm über alle Läufe gezählt)
- nicht unter `exclude`, und Name oder Produkt passen zu keinem Negativ-Keyword
- bisher weniger als `max_auto` (Standard 6) Firmen automatisch aufgenommen

Die Website wird in Wikidata gesucht; wird keine gefunden, werden nur Nachrichten gesammelt. Ab dem nächsten Lauf wird die Firma wie alle anderen behandelt und im Dashboard mit „Added by radar“ markiert.

| Wunsch | Was tun |
|---|---|
| Firma soll nie aufgenommen werden | Namen unter `radar: exclude:` eintragen |
| strengere oder lockerere Regeln | `min_threat`, `min_mentions`, `max_auto` ändern |
| nur vorschlagen, nie aufnehmen | `auto_add: false` |
| aufgenommene Firma dauerhaft und sauber pflegen | als normalen Block in `competitors.yaml` übernehmen (Website und Suchbegriffe prüfen), dann aus `data/auto_wettbewerber.json` löschen |
| aufgenommene Firma wieder entfernen | unter `exclude` eintragen **und** ihren Eintrag in `data/auto_wettbewerber.json` löschen (`exclude` blendet sie nur beim Laden aus; der Eintrag bleibt, bis man ihn löscht) |

Unter `not_target_markets` steht in Worten, welche Märkte Threedy nicht verfolgt; Firmen, die nur dort aktiv sind, bekommen von der KI Gefahr 1 oder 2.

## 10. Threedys Google-Ads-Keywords

`config/keywords.yaml` enthält Threedys Keywords aus Google Ads in vier Gruppen:

| Gruppe | Wofür das Programm sie nutzt |
|---|---|
| `branded` | prüft, ob Slogans und Namensvarianten auf Threedys eigenen Seiten stehen (der Markenname vorne wird beim Suchen weggelassen) |
| `solution` | prüft für jedes Keyword, ob Threedy und die Wettbewerber es auf ihren Seiten verwenden. **Gap** = ein Wettbewerber nutzt die Phrase, Threedy nicht. Fließt in die KI-Empfehlungen ein |
| `competitor` | ordnet jedes Keyword über Name und `aliases` einer beobachteten Firma zu. Nicht Zuordenbares steht mit den meisten Impressionen zuerst im Dashboard; kommt dort eine Marke oft vor, als Wettbewerber oder Alias aufnehmen |
| `negative` | filtert Markt-News (Treffer im Titel) und Radar-Firmen (Treffer im Namen oder mehrteiliger Treffer im Produkt) |

`match_type`: `exact` = genau dieser Begriff, `phrase` = diese Wortfolge, `broad` = alle Wörter irgendwo. Leerzeichen und Bindestrich gelten gleich (`web based` = `web-based`).

**Aktualisieren (lokal):** Die vier Berichte in Google Ads als .xlsx exportieren. Im Dateinamen muss `branded`, `solution`, `competitor` bzw. `negative` vorkommen. Dann:

```bash
.venv/bin/python -m ci keywords "Branded….xlsx" "Solution Awareness.xlsx" "Competitors….xlsx" "Negative….xlsx"
```

und `config/keywords.yaml` committen. Der Import schreibt die ganze Datei neu. Einzelne Keywords kann man auch direkt auf GitHub in der Datei ergänzen oder löschen, eine Zeile = ein Keyword.

**Filtereinstellungen** in `competitors.yaml` unter `negative_filter:`: `market_news` und `radar` schalten den Filter ein oder aus. Unter `ignore` stehen Negativ-Keywords, die zu allgemein zum Filtern sind (z. B. würde „architecture“ sonst „network architecture“ treffen). Was gefiltert wurde, steht ganz unten in der Dashboard-Ansicht „Target keywords“.

## 11. Begriffe vereinheitlichen (Synonyme)

Unter `keyword_synonyms:` werden Varianten als ein Begriff gezählt, z. B. zählen „collaborative review“ und „engineering review“ als „design review“. Eine Zeile `Hauptbegriff: [Variante 1, Variante 2]` ergänzen. Gilt für Keywords, Nutzenversprechen und Anwendungsfälle, ab dem nächsten Lauf. Begriffe kleinschreiben.

## 12. Sichtbarkeit in KI-Antworten (AISEO)

Unter `ai_visibility: questions:` stehen die Käuferfragen, die der KI jede Woche gestellt werden (derzeit 14, englisch und deutsch). Je Frage nennt die KI bis zu 8 Anbieter. Das Programm zählt, welche beobachteten Firmen (Name oder Alias) genannt werden und an welcher Stelle.

- **Anteil** = bei wie vielen Fragen eine Firma genannt wird.
- **Mittlerer Platz** = an welcher Stelle sie im Schnitt genannt wird (1 = zuerst).
- Der Verlauf hält die letzten 52 Läufe.

Wichtig: Das Modell antwortet aus seinem Trainingswissen und sucht nicht live im Netz. Der Wert zeigt, wie präsent eine Marke im „Gedächtnis“ von KI-Assistenten ist, und ist vor allem im Verlauf über die Wochen aussagekräftig. Ein Modellwechsel verändert die Werte. Fragen an aktuelle Kampagnen anpassen, aber einen festen Kern behalten, damit der Verlauf vergleichbar bleibt.

## 13. Ergebnisse lesen: Kriterien und Formeln

### Scorecard (1–5 je Firma und Kriterium; die Begründung steht im Tooltip)

| Kriterium | Berechnung |
|---|---|
| Source coverage | Punkte: Zahl der Seitentypen ÷ 2 (höchstens 2) + 1 bei ≥ 5 News-Artikeln + 1 bei eigenen Presseseiten + 1 bei mehr als einer Sprache oder Region; Wert = 1 + Punkte, höchstens 5 |
| Keyword visibility | Zahl verschiedener Keywords, relativ zur Firma mit den meisten (beste = 5) |
| Messaging clarity | Durchschnitt der KI-Bewertung „Klarheit“ über die Seiten der Firma |
| Proof points | Belege + genannte Kunden + 2 × Zahl der Belegarten, relativ zur besten Firma |
| Regional variation | mit EU-US-Seitenpaaren: 2 + (klare Unterschiede ÷ 3), höchstens 5; Länderversionen ohne passendes Paar: 1; nur eine Version: 1 |
| CTA strategy | Zahl verschiedener CTA-Typen, höchstens 5 |
| Change activity | 1 + Zahl der Änderungen und neuen Seiten im Änderungsprotokoll, höchstens 5 |

„Relativ“ heißt: Die beste Firma bekommt 5, die anderen anteilig weniger (1 + 4 × Wert ÷ bester Wert). Ein niedriger Wert in einem relativen Kriterium heißt nicht, dass es absolut schlecht ist.

### KPIs (aus dem Projektauftrag)

| KPI | Definition |
|---|---|
| Competitors tracked | Wettbewerber mit mindestens einer erfassten Seite (EU / USA) |
| Keywords per competitor | durchschnittliche Zahl verschiedener Keywords |
| Recurring messaging themes | Themen, die ≥ 2 Wettbewerber nutzen, + Nutzenversprechen, die ≥ 2 Wettbewerber nutzen |
| Regional differences | Themen, deren Anteil sich zwischen EU- und US-Anbietern um ≥ 34 Prozentpunkte unterscheidet, + Unterschiede zwischen EU- und US-Seiten derselben Firma (Themen, CTA-Typen, Belegarten) |
| Gaps for Threedy | Themen mit Status Gap oder Under-weighted + CTA-Typen, die ≥ 2 Wettbewerber nutzen, Threedy nicht, + bis zu 10 Keyword-Lücken |
| Ads keywords on Threedy's pages | Solution-Keywords, die wörtlich auf Threedys erfassten Seiten stehen |
| Update frequency | Rhythmus und Datum des letzten Laufs, Zahl der Erfassungsfehler |

### Lücken für Threedy (Thementabelle)

| Status | Bedeutung |
|---|---|
| Gap | mindestens 2 Wettbewerber nutzen das Thema, Threedy gar nicht |
| Under-weighted | Threedy nutzt es auf weniger als halb so vielen Seiten (Anteil) wie der Wettbewerber-Schnitt |
| Strength | Threedy nutzt es, und höchstens ein Wettbewerber auch |
| At parity | beide nutzen es in ähnlichem Umfang |
| Open field | niemand oder nur ein Wettbewerber nutzt es, Threedy nicht |

Keyword-Lücken: Keywords, die mindestens 2 Wettbewerber nutzen und die auf keiner erfassten Threedy-Seite vorkommen. Die Empfehlungen sind Vorschläge der KI, keine Entscheidungen.

### Themen-Heatmap

Anteil der erfassten Seiten einer Firma, die ein Thema abdecken. Firmen mit wenigen Seiten haben schnell 0 % oder 100 %; für faire Vergleiche ähnlich viele Seiten je Firma erfassen.

### Ansicht „Changes“

| Art | Bedeutung | Was tun |
|---|---|---|
| First captured | Seite zum ersten Mal erfasst (Grundstand) | nichts |
| New page | nach dem Grundstand neu aufgetauchte Seite (z. B. neues Produkt, neue Branche) | ansehen: neue Positionierung? |
| Changed: Main message | Hauptaussage der Seite ist anders | häufig ein Repositionierungs-Signal |
| Changed: Themes / Value claims | neue oder entfernte Themen und Nutzenversprechen | mit Threedys eigener Botschaft vergleichen |
| Changed: Industries | neue oder entfernte Zielbranchen | Branchenstrategie prüfen |
| Changed: CTA types | andere Handlungsaufforderung, z. B. plötzlich „Free trial“ | Angebotsstrategie prüfen |
| Changed: Headings | nur Überschriften anders | meist kleine Textpflege |

### CSV-Downloads

Dashboard → Sources → „Download the data“, oder direkt `https://<konto>.github.io/<repo>/findings_pages.csv` (auch `findings_news.csv`, `changes.csv`). Trenner ist das Semikolon, mehrere Werte in einer Zelle sind mit ` | ` getrennt, Kodierung UTF-8 mit BOM. Excel mit deutschen Ländereinstellungen öffnet sie per Doppelklick; mit englischen Einstellungen **Daten → Aus Text/CSV** wählen und das Semikolon als Trenner angeben.

## 14. Besonderheiten je Wettbewerber

| Firma | Besonderheit |
|---|---|
| Threedy | Referenz (`reference: true`), wird immer mit allen anderen verglichen |
| Vertex Software | mehrdeutiger Name, deshalb tragen die News-Suchbegriffe immer ein Zusatzwort („3D“, „PLM“). Kommt in Threedys Ads-Keywords nicht vor (mit Threedy klären) |
| Tech Soft 3D | SpinFire (Actify) und Theorem Solutions gehören zu Tech Soft 3D; actify.com und theorem.com leiten weiter, deshalb als Aliase eingetragen |
| KISTERS 3DViewStation | die deutschen Seiten (`/de/`) sind per robots.txt gesperrt, deshalb nur englische Seiten. Nicht in Threedys Ads-Keywords (mit Threedy klären) |
| PTC Creo View | deutsche und englische Seiten als Paare (`/de/` gegen `/en/`) |
| Siemens Teamcenter | 2026 nach siemens.com umgezogen; en-gb (EU) gegen en-us (USA) als sauberes englisches Paar |
| Dassault 3DEXPERIENCE | deutsche und englische Seiten als Paare |
| NVIDIA Omniverse | de-de (EU) gegen en-us (USA) |
| CoLab Software | Hauptsitz Kanada, als USA geführt (nordamerikanischer Markt). Die Produkttour lädt nur per JavaScript und ist über `exclude_pages` ausgeschlossen |
| Autodesk | Start ist die Viewer-SDK-Seite der Autodesk Platform Services. Die Fusion-Seiten sperren GitHub (403) und kommen aus dem Internet Archive |
| Hololight | Hauptsitz Innsbruck (AT), als EU geführt |
| Rockwell Automation (Radar) | vom Radar aufgenommen; die Startseite sperrt GitHub (403) und kommt aus dem Internet Archive |
| Schneider Electric, Emerson | aus dem Radar ausgeschlossen (`radar: exclude:`); ein Emerson-Duplikat wurde von Hand aus `data/auto_wettbewerber.json` entfernt |

## 15. Wenn etwas nicht funktioniert

| Meldung oder Anzeichen | Bedeutung | Lösung |
|---|---|---|
| Mail „Run failed“ von GitHub | Lauf abgebrochen | Actions → fehlgeschlagener Lauf → roten Schritt öffnen und Meldung lesen |
| YAML-Fehler mit Zeilenangabe | `competitors.yaml` oder `keywords.yaml` ist fehlerhaft | Einrückung, Doppelpunkt oder Anführungszeichen in dieser Zeile korrigieren (Abschnitt 3) |
| „Not a single page could be fetched“ | Netzwerk oder alle Quellen ausgefallen | später erneut starten; bleibt es so, Adressen prüfen |
| Sources: „404“ | Seite gibt es nicht mehr | neue Adresse in `competitors.yaml` eintragen |
| „blocked by robots.txt“ | Website verbietet automatische Abrufe | Seite weglassen oder von Hand prüfen |
| „almost no text“ | Inhalt wird per JavaScript geladen | andere Seite nehmen oder unter `exclude_pages` eintragen |
| „403 … · Internet Archive: no archive copy from the last 21 days“ | Website sperrt GitHub, und das Archiv hat keine aktuelle Kopie | meist im nächsten Lauf behoben (das Archiv wurde um eine Kopie gebeten); sonst `archive_max_age_days` erhöhen oder Seite ersetzen |
| Hinweis „pages block automated access from GitHub“ | es wurden Archivkopien verwendet | nichts zu tun; das Datum der Kopie steht dabei |
| „news queries failed … 429 Too Many Requests“ | Google hat den Lauf trotz Wiederholungen gebremst | gelegentlich unbedenklich; passiert es jede Woche, Suchbegriffe je Firma verringern |
| „AI request failed … timed out“ | Modell zu langsam oder überlastet | kleineres Modell in `AI_MODEL` |
| „AI request failed … 401/403“ | Schlüssel abgelaufen oder ungültig | Secret `AI_API_KEY` erneuern |
| „AI not responding – remaining pages in fallback mode“ | drei KI-Fehler in Folge | Schlüssel, Modellname und Statusseite des Anbieters prüfen |
| Hinweis „Fallback mode“ im Dashboard | kein KI-Schlüssel hinterlegt | Secrets setzen (Abschnitt 8) |
| Lauf dauert fast 60 Minuten | viele Seiten werden neu ausgewertet (neuer Prompt oder neues Modell) oder Google-Wartezeiten | meist nur einmalig; sonst `max_pages_per_company` oder Suchbegriffe verringern |
| Push schlägt bei „Save results in the repository“ fehl | jemand hat das Repository während des Laufs geändert | erneut starten; der Schritt holt Änderungen vor dem Push bereits ab |
| Dashboard wird nicht aktualisiert | GitHub Pages ausgeschaltet oder falsche Quelle | Settings → Pages → Source: GitHub Actions |

## 16. Lokal ausführen

Nur für den Keyword-Import, für Tests oder wenn GitHub nicht verfügbar ist. Voraussetzung: Python 3.11 oder neuer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env              # KI-Schlüssel eintragen
.venv/bin/python -m ci models     # welche Modelle der Schlüssel nutzen darf
.venv/bin/python -m ci all        # sammeln + auswerten + Dashboard bauen
open docs/index.html
```

Einzelne Schritte: `python -m ci collect`, `python -m ci analyze`, `python -m ci build`. Die alten deutschen Befehle (`alles`, `sammeln`, `auswerten`, `seite`, `modelle`) funktionieren weiter. Ein lokaler Lauf ändert `data/` und `docs/`; diese vor dem nächsten GitHub-Lauf committen oder verwerfen, sonst gibt es Konflikte. Hinweis: Von einem normalen Internetanschluss aus gehen die Seiten, die GitHub sperren, direkt auf. Lokale Ergebnisse können deshalb leicht vom GitHub-Lauf abweichen.

## 17. Checkliste für die Übergabe

- [ ] Repository in das GitHub-Konto von Threedy übertragen (Settings → General → Danger Zone → Transfer) oder dort neu anlegen und den Code hochladen.
- [ ] Die drei Secrets `AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL` mit Threedys eigenem Anbieter setzen (Abschnitt 8). Der GWDG-Schlüssel funktioniert nach dem Projekt nicht mehr.
- [ ] Settings → Pages → Source: **GitHub Actions**. Die neue Adresse des Dashboards notieren.
- [ ] Sicherstellen, dass die Verantwortlichen die GitHub-Mails zu fehlgeschlagenen Läufen bekommen (Watch → Custom → Actions oder als Besitzer des Repositorys).
- [ ] Den User-Agent `PFH-Praxisprojekt-Wettbewerbsanalyse` in `ci/sammeln.py` durch einen Threedy-Namen ersetzen.
- [ ] Einen Lauf von Hand starten und das Dashboard prüfen.
- [ ] Wettbewerberliste und KI-Fragen einmal im Quartal durchsehen; Google-Ads-Keywords nach jeder Kampagnenänderung aktualisieren.
- [ ] Mit Threedy klären, ob Vertex und KISTERS auf der Liste bleiben (sie kommen in den Ads-Keywords nicht vor).

**Bewusst nicht abgedeckt:** Die Anzeigen-Bibliotheken von LinkedIn und Google sowie Suchergebnisseiten haben keine offene Schnittstelle bzw. verbieten automatische Abrufe. Sie sind deshalb nicht automatisiert und können bei Bedarf von Hand ergänzt werden.
