# Competitive Intelligence for Threedy

Prototype from the PFH practice project (winter term 2026/27). It monitors how Threedy's competitors present their products in Europe and the USA and shows the result as a dashboard in the browser.

**Dashboard:** https://laurabgr.github.io/Threedy/ · **Maintenance guide:** [MAINTENANCE.md](MAINTENANCE.md) · German: [README.de.md](README.de.md), [WARTUNG.md](WARTUNG.md)

**What happens every week, automatically:**

1. **Collect:** public web pages (home, product, solution, pricing and comparison pages via the sitemap), news (Google News and Bing News, EU and USA), the companies' own press and blog pages, market news. Pages that block GitHub are taken from the Internet Archive
2. **Analyze:** an AI reads every page with a fixed prompt and always returns the same format: message, value proposition, keywords (category/product/problem), themes, CTAs, proof points and proof types, industries, tone, clarity. Plus news digests per company
3. **Watch:** competitor radar (new companies in the news, added automatically if the threat is high) and visibility in AI answers (AISEO)
4. **Compare:** changes since the previous run, scorecard with fixed criteria, gaps and recommendations for Threedy, KPIs from the project brief, comparison with Threedy's own Google Ads keywords (negative keywords filter market news and the radar)
5. **Summarize:** What changed, Why it matters, Market patterns, EU vs. USA, What Threedy should do next
6. **Publish:** `docs/index.html` is rebuilt and published via GitHub Pages. All findings are also available as CSV tables (`findings_pages.csv`, `findings_news.csv`, `changes.csv`)

## Folders

| Folder | Content |
|---|---|
| `config/competitors.yaml` | **the list of competitors and sources** and all settings – the only file you adjust regularly |
| `config/keywords.yaml` | Threedy's Google Ads keywords (branded, solution, competitor, negative), import with `python -m ci keywords <reports.xlsx>` |
| `prompts/` | the AI prompts as plain text, editable without programming |
| `ci/` | the program (Python) |
| `data/` | collected snapshots, analyses, change log |
| `docs/` | the finished dashboard |
| `.github/workflows/weekly.yml` | the automatic weekly run |

## Try it locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env            # enter the AI key
.venv/bin/python -m ci models   # lists the models the key may use
.venv/bin/python -m ci all      # collect + analyze + build the dashboard
open docs/index.html
```

Without a key, a **fallback mode** runs that determines keywords and themes roughly by keyword matching, so everything can be tested before an AI is connected.

Single steps: `python -m ci collect`, `python -m ci analyze`, `python -m ci build`.

## Setting it up on GitHub (once)

1. Create a repository (ideally directly in Threedy's GitHub account, or transfer it there later) and upload this folder:
   ```bash
   git init && git add . && git commit -m "Prototype"
   git branch -M main
   git remote add origin https://github.com/<account>/<repo>.git
   git push -u origin main
   ```
2. **Settings → Secrets and variables → Actions → New repository secret**, three entries:
   - `AI_BASE_URL` = address of the API, e.g. `https://chat-ai.academiccloud.de/v1` (GWDG) or `https://api.openai.com/v1`
   - `AI_API_KEY` = your API key
   - `AI_MODEL` = a model from `python -m ci models`
3. **Settings → Pages → Source: GitHub Actions**
4. **Actions → Weekly competitive analysis → Run workflow** for the first run. After that it runs every Monday on its own.
5. The dashboard address is then shown under Settings → Pages (e.g. `https://<account>.github.io/<repo>/`).

If a run fails, GitHub automatically e-mails the repository owners.

## Collection rules

- only publicly accessible pages, no logins
- `robots.txt` is respected: blocked pages are skipped and listed under "Sources"
- at most one request every 2 seconds per website, a clear identifier in the user agent
- pages that block requests from GitHub's servers are taken from the public Internet Archive (archive.org), never pages forbidden by `robots.txt`
- the ad libraries of LinkedIn and Google have no open interface and are deliberately not automated

More on maintenance: [MAINTENANCE.md](MAINTENANCE.md)
