# jobs

<p align="center">
  <strong>Every job in the economy, visualized. Area = workers. Color = your question.</strong>
</p>

<p align="center">
  Interactive labor market treemap — scrapes national occupation databases, scores them with LLM prompts on any axis, renders employment-weighted visualizations.
</p>

<p align="center">
  <a href="https://karpathy.ai/jobs/">Live Demo</a> •
  <a href="#getting-started">Getting Started</a> •
  <a href="#data-pipeline">Pipeline</a> •
  <a href="#adding-custom-layers">Custom Layers</a> •
  <a href="#multi-country-support">Multi-Country</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/frontend-zero_deps-green" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/license-MIT-brightgreen" alt="MIT License">
  <img src="https://img.shields.io/badge/occupations-342-orange" alt="342 Occupations">
</p>

---

## The Problem

National statistics offices publish detailed occupation data — pay, employment, growth projections, education requirements — but it's buried across hundreds of pages with no way to see the big picture. You can't visually compare software developers to nurses to electricians in terms of employment scale, pay, or how exposed they are to emerging technologies.

There is no tool that lets you take a custom question ("which jobs are most exposed to AI?", "which jobs can go fully remote?", "which jobs are vulnerable to robotics?"), score every occupation against it with an LLM, and immediately see the answer as a color layer on a map of the entire labor market.

## The Solution

Jobs is a data pipeline + interactive visualization that scrapes national occupation databases, extracts structured data, scores them with LLM prompts on any axis you define, and renders everything as a treemap where **area = employment** and **color = your chosen metric**.

One new scoring prompt becomes a full pipeline run → scored JSON → new color layer on the visualization in under 10 minutes.

## See in Action

> **[Live Demo →](https://karpathy.ai/jobs/)**

The treemap renders 342 occupations as rectangles. Area is proportional to total employment (143M jobs in the US). Color encodes your selected metric. Hover any tile for detailed stats. Click to open the source page.

## Core Features

| Feature | Description |
|---------|-------------|
| Interactive treemap | Canvas-rendered squarified treemap — area proportional to employment. Hover for details, click to open source page |
| 4 color layers | Toggle between Outlook, Median Pay, Education Requirements, and Digital AI Exposure |
| LLM scoring pipeline | Write a prompt, score all occupations via OpenRouter API, get a new color layer. Incremental checkpointing — resumable on interruption |
| Real-time search | Filter/highlight occupations by name or category. Non-matches dim instantly |
| Full data extraction | Pay (annual + hourly), education, job count, growth projections, SOC codes — all parsed from raw HTML |
| Multi-country support | Extensible pipeline architecture — add any country with a scraper + parser |
| Compact data format | Pipeline produces a single `data.json` (~50KB) that powers the entire frontend |
| Zero frontend dependencies | Single HTML file, inline CSS/JS, no build step. Serve statically anywhere |
| Cache-first pipeline | Every stage checks for existing output. Re-runs only what's needed |
| Resumable scoring | `scores.json` checkpointed after each LLM call. Kill and restart without losing progress |
| Prompt export | `prompt.md` packages all data (~45K tokens) for pasting into any LLM for conversational analysis |

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Data Pipeline                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Country Data Source (e.g. BLS, ONS, StatCan)                        │
│       │                                                              │
│       ▼ scrape.py (Playwright / API client)                          │
│  html/*.html — raw source of truth                                   │
│       │                                                              │
│       ├──▶ parse_detail.py + process.py                              │
│       │         ▼                                                    │
│       │    pages/*.md — clean Markdown per occupation                 │
│       │         │                                                    │
│       │         ▼ score.py (LLM via OpenRouter)                      │
│       │    scores.json — {exposure: 0-10, rationale} × N             │
│       │                                                              │
│       └──▶ make_csv.py                                               │
│                 ▼                                                    │
│            occupations.csv — structured stats                        │
│                                                                      │
│  scores.json + occupations.csv                                       │
│       │                                                              │
│       ▼ build_site_data.py                                           │
│  site/data.json — compact merged JSON                                │
│       │                                                              │
│       ▼                                                              │
│  site/index.html — interactive treemap (single file, no deps)        │
│                                                                      │
├─────────────────────────────────────────────────────────────────────┤
│                        Frontend (Canvas)                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Squarified Treemap          Color Scales         Controls           │
│    Two-level hierarchy:        Outlook (green→red)   Layer toggle    │
│    Category → Occupation       Pay (log scale)       Search filter   │
│    Area ∝ employment           Education (ordinal)   Country select  │
│                                Exposure (0-10)       Gradient legend │
│                                                                      │
│  Tooltip: pay, jobs, outlook, education, AI rationale                │
│  Click: opens source page                                            │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Tech Stack

**Pipeline**

| Component | Technology |
|-----------|-----------|
| Runtime | Python 3.10+, managed with `uv` |
| Scraping | Playwright (browser automation) |
| Parsing | BeautifulSoup4 (HTML → structured data) |
| HTTP | httpx (LLM API calls) |
| Secrets | python-dotenv |

**LLM Scoring**

| Component | Technology |
|-----------|-----------|
| API | OpenRouter (default model: Gemini Flash) |
| Output | Structured JSON, temperature 0.2 |
| Compatibility | Any model accessible via OpenRouter |

**Frontend**

| Component | Technology |
|-----------|-----------|
| Framework | None — vanilla JS |
| Rendering | Canvas 2D API |
| Packaging | Single HTML file (~600 lines), no build step |

## Getting Started

### Prerequisites

- Python 3.10+ with [uv](https://docs.astral.sh/uv/)
- OpenRouter API key (for scoring only)

### Install

```bash
git clone https://github.com/karpathy/jobs
cd jobs
uv sync
uv run playwright install chromium
```

### Configure

Create `.env` in the project root:

```env
OPENROUTER_API_KEY=your_key_here
```

### Run the Pipeline

```bash
# 1. Scrape BLS pages (non-headless browser, ~15 min first time)
uv run python scrape.py

# 2. Convert HTML → Markdown
uv run python process.py

# 3. Extract structured CSV
uv run python make_csv.py

# 4. Score AI exposure via LLM (~5 min, resumable)
uv run python score.py

# 5. Build frontend data
uv run python build_site_data.py

# 6. Serve locally
cd site && python -m http.server 8000
```

### Verify It Works

Open http://localhost:8000 — you should see the treemap with 342 colored tiles.

## Data Pipeline

| Stage | Script | Input | Output | Notes |
|-------|--------|-------|--------|-------|
| Bootstrap | `parse_occupations.py` | `occupational_outlook_handbook.html` | `occupations.json` | Run once to build master list |
| Scrape | `scrape.py` | BLS website | `html/*.html` | Non-headless Chromium, cached |
| Parse | `process.py` | `html/*.html` | `pages/*.md` | Uses `parse_detail.py` |
| Tabulate | `make_csv.py` | `html/*.html` | `occupations.csv` | Pay, education, jobs, outlook |
| Score | `score.py` | `pages/*.md` | `scores.json` | LLM scoring, incremental |
| Build | `build_site_data.py` | CSV + scores | `site/data.json` | Merged compact JSON |
| Prompt | `make_prompt.py` | All data | `prompt.md` | ~45K tokens, for LLM chat |

## Multi-Country Support

The pipeline is designed to support multiple countries. Each country gets its own data directory and scraper, feeding into the same frontend with a country selector.

| Country | Source | Status | Occupations | Data Fields |
|---------|--------|--------|-------------|-------------|
| 🇺🇸 US | Bureau of Labor Statistics (OOH) | ✅ Complete | 342 | Pay, jobs, outlook, education, SOC |
| 🇬🇧 UK | ONS (ASHE + SOC 2020) | 🚧 In progress | ~370 | Pay, jobs, education |
| 🇨🇦 Canada | StatCan (NOC) | 📋 Planned | ~500 | Pay, jobs, education |
| 🇦🇺 Australia | ABS + Jobs & Skills Australia | 📋 Planned | ~350 | Pay, jobs, outlook |

### Adding a New Country

1. Create a directory: `uk/`, `ca/`, `au/`
2. Write a scraper that produces `html/` or fetches API data
3. Write a parser that produces `occupations.csv` with standard columns
4. Run `score.py` against the parsed Markdown descriptions
5. Run `build_site_data.py` to merge into `site/data.json`

The LLM scoring works for any country — occupation descriptions are sent to the model with the same rubric regardless of source.

## Adding Custom Layers

The scoring pipeline is designed to be forked. To add a new color layer:

1. **Write a prompt** — Define a scoring rubric (0-10 scale) in `score.py`'s `SYSTEM_PROMPT`
2. **Run scoring** — `uv run python score.py --model google/gemini-3-flash-preview`
3. **Rebuild data** — `uv run python build_site_data.py`
4. **Add frontend toggle** — Add a button to `site/index.html` and a color function

**Example prompts you could write:**

| Layer | Question |
|-------|----------|
| Robotics exposure | How vulnerable is this job to humanoid robots? |
| Remote feasibility | Can this job be done 100% remotely? |
| Offshoring risk | How easily could this job move overseas? |
| Climate impact | Will the net-zero transition grow or shrink this job? |
| Burnout risk | How high is turnover/burnout pressure? |

Each occupation's Markdown description (~1-2K tokens) is sent to the LLM with your rubric. The LLM returns `{score: 0-10, rationale: "..."}`.

## Scoring Methodology

Each occupation is scored on a **Digital AI Exposure** axis from 0 to 10:

| Score | Tier | Examples |
|-------|------|----------|
| 0–1 | Minimal | Roofers, landscapers, construction laborers |
| 2–3 | Low | Electricians, plumbers, firefighters |
| 4–5 | Moderate | Registered nurses, police officers, veterinarians |
| 6–7 | High | Teachers, managers, accountants, journalists |
| 8–9 | Very high | Software developers, graphic designers, translators |
| 10 | Maximum | Data entry clerks, telemarketers |

**Key heuristic:** If the job can be done entirely from a home office on a computer, AI exposure is inherently high (7+). Jobs requiring physical presence have a natural barrier.

**What the score is NOT:**
- A prediction that the job will disappear
- An account of demand elasticity or regulatory barriers
- A rigorous economic forecast

## Project Structure

```
├── site/
│   ├── index.html              # Interactive treemap (single file, no deps)
│   └── data.json               # Compact frontend data
│
├── html/                       # Raw HTML from BLS (source of truth, ~40MB)
├── pages/                      # Clean Markdown per occupation
│
├── uk/                         # UK pipeline (in progress)
│
├── scrape.py                   # Playwright scraper (US/BLS)
├── parse_detail.py             # HTML → Markdown parser
├── process.py                  # Batch HTML → Markdown
├── make_csv.py                 # HTML → structured CSV
├── score.py                    # LLM scoring pipeline
├── build_site_data.py          # Merge CSV + scores → site data
├── make_prompt.py              # Generate prompt.md
├── parse_occupations.py        # Bootstrap: build master occupation list
│
├── occupations.json            # Master list: 342 occupations
├── occupations.csv             # Structured stats: pay, education, jobs, outlook
├── scores.json                 # AI exposure scores (0-10) + rationales
├── prompt.md                   # All data for LLM conversations (~45K tokens)
│
├── pyproject.toml              # Dependencies
├── .env                        # API keys (not committed)
└── README.md
```

## Roadmap

- [x] BLS data scraping + parsing pipeline
- [x] LLM-powered AI exposure scoring
- [x] Interactive treemap visualization
- [x] 4 color layers (Outlook, Pay, Education, AI Exposure)
- [x] Real-time search/filter
- [ ] UK labor market (ONS ASHE + SOC 2020)
- [ ] Canada labor market (StatCan NOC)
- [ ] Australia labor market (ABS)
- [ ] Country selector in frontend
- [ ] Additional scoring layers (robotics, remote work, offshoring)
- [ ] Sortable table view alternative
- [ ] URL hash state for sharing
- [ ] Historical trend sparklines
- [ ] Multi-LLM consensus scoring
- [ ] Occupation detail pages (per-job deep dive)
- [ ] Embedding-based clustering (2D scatter alternative)

## Development

```bash
# Install dependencies
uv sync

# Run full pipeline (US)
uv run python scrape.py && uv run python process.py && uv run python make_csv.py && uv run python score.py && uv run python build_site_data.py

# Serve frontend
cd site && python -m http.server 8000

# Score with a different model
uv run python score.py --model anthropic/claude-sonnet-4

# Score a subset (for testing)
uv run python score.py --start 0 --end 10

# Re-score with force (ignore cache)
uv run python score.py --force
```

## License

MIT
