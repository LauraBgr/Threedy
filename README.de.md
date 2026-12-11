# Competitive Intelligence für Threedy

Prototyp aus dem PFH-Praxisprojekt (WiSe 2026/27). Er beobachtet, wie Wettbewerber von Threedy in Europa und den USA ihre Produkte darstellen, und zeigt das Ergebnis als Dashboard im Browser.

Englische Hauptfassung: [README.md](README.md). Dateien, Einstellungen und Befehle heißen englisch.

**Ablauf, jede Woche automatisch:**

1. **Sammeln:** öffentliche Webseiten (Startseite, Produkt-, Lösungs-, Preis- und Vergleichsseiten über die Sitemap), Nachrichten (Google News und Bing News, EU und USA), eigene Presse- und Blogseiten der Firmen, Markt-News
2. **Auswerten:** eine KI liest jede Seite mit einem festen Prompt und liefert immer dasselbe Format: Botschaft, Wertversprechen, Keywords (Kategorie/Produkt/Problem), Themen, CTAs, Belege und Belegarten, Branchen, Ton, Klarheit. Dazu News-Zusammenfassungen je Firma
3. **Beobachten:** Wettbewerber-Radar (neue Firmen in den Nachrichten, automatisch aufgenommen bei hoher Gefahr) und Sichtbarkeit in KI-Antworten (AISEO)
4. **Vergleichen:** Änderungen seit dem Vorlauf, Scorecard nach festen Kriterien, Lücken und Empfehlungen für Threedy, KPIs aus dem Projektauftrag, Abgleich mit Threedys eigenen Google-Ads-Keywords (Negativ-Keywords filtern Markt-News und Radar)
5. **Zusammenfassen:** What changed, Why it matters, Market patterns, EU vs. USA, What Threedy should do next
6. **Veröffentlichen:** `docs/index.html` wird neu gebaut und über GitHub Pages bereitgestellt: https://laurabgr.github.io/Threedy/. Alle Funde gibt es zusätzlich als CSV-Tabellen (`findings_pages.csv`, `findings_news.csv`, `changes.csv`) zum Weiterverarbeiten

## Ordner

| Ordner | Inhalt |
|---|---|
| `config/competitors.yaml` | **die Liste der Wettbewerber und Quellen** und alle Einstellungen, das einzige, was man regelmäßig anpasst |
| `config/keywords.yaml` | Threedys Google-Ads-Keywords (branded, solution, competitor, negative), Import mit `python -m ci keywords <Berichte.xlsx>` |
| `prompts/` | die beiden Prompts als Text, ändern ohne Programmieren |
| `ci/` | das Programm (Python) |
| `data/` | gesammelte Schnappschüsse, Auswertungen, Änderungsprotokoll |
| `docs/` | das fertige Dashboard |
| `.github/workflows/weekly.yml` | der automatische Wochenlauf |

## Lokal ausprobieren

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # KI-Schlüssel eintragen
.venv/bin/python -m ci models   # zeigt, welche Modelle der Schlüssel nutzen darf
.venv/bin/python -m ci all      # sammeln + auswerten + Dashboard bauen
open docs/index.html
```

Ohne Schlüssel läuft ein **Ersatzmodus**, der Keywords und Themen nur grob per Stichwortsuche bestimmt. So lässt sich alles testen, bevor die KI angeschlossen ist.

Einzelne Schritte: `python -m ci collect`, `python -m ci analyze`, `python -m ci build` (die alten deutschen Befehle funktionieren weiter).

## Einrichtung auf GitHub (einmalig)

1. Neues Repository anlegen (am besten gleich im GitHub-Konto von Threedy oder später dorthin übertragen) und diesen Ordner hochladen:
   ```bash
   git init && git add . && git commit -m "Prototyp"
   git branch -M main
   git remote add origin https://github.com/<konto>/<repo>.git
   git push -u origin main
   ```
2. **Settings → Secrets and variables → Actions → New repository secret**, drei Einträge:
   - `AI_BASE_URL` = Adresse der Schnittstelle, z. B. `https://chat-ai.academiccloud.de/v1` (GWDG) oder `https://api.openai.com/v1`
   - `AI_API_KEY` = euer API-Schlüssel
   - `AI_MODEL` = ein Modell aus `python -m ci models`
   (Die alten Namen `KI_BASIS_URL`, `KI_SCHLUESSEL`, `KI_MODELL` funktionieren weiter.)
3. **Settings → Pages → Source: GitHub Actions**
4. **Actions → Weekly competitive analysis → Run workflow**, für den ersten Lauf. Danach läuft er jeden Montag von allein.
5. Die Adresse des Dashboards steht danach unter Settings → Pages (z. B. `https://<konto>.github.io/<repo>/`).

Schlägt ein Lauf fehl, schickt GitHub automatisch eine Mail an die Besitzer des Repositorys.

## Regeln beim Sammeln

- nur öffentlich zugängliche Seiten, keine Logins
- `robots.txt` wird beachtet: gesperrte Seiten werden ausgelassen und unter „Quellen“ angezeigt
- höchstens eine Anfrage alle 2 Sekunden pro Website, eindeutige Kennung im User-Agent
- Seiten, die Abrufe aus den GitHub-Servern sperren, kommen aus dem öffentlichen Internet Archive (archive.org), nie Seiten, die `robots.txt` verbietet
- Anzeigen-Bibliotheken von LinkedIn und Google haben keine offene Schnittstelle und sind bewusst nicht automatisiert

Weitere Hinweise zur Pflege: [WARTUNG.md](WARTUNG.md)
