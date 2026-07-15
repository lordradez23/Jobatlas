# UK Pipeline

UK labor market data from the Office for National Statistics (ONS).

## Data Sources

| Source | What | URL |
|--------|------|-----|
| ASHE Table 14 | Median pay + employment by SOC 2020 4-digit code | [ONS ASHE](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/occupation4LDigitsoc2020LAshetable14) |
| SOC 2020 | Occupation titles, descriptions, hierarchy (~370 unit groups) | [ONS SOC 2020](https://www.ons.gov.uk/methodology/classificationsandstandards/standardoccupationalclassificationsoc/soc2020) |

## Pipeline

```bash
# 1. Download ONS data files
uv run python uk/fetch_data.py

# 2. Parse Excel → CSV + Markdown
uv run python uk/parse_data.py

# 3. Score AI exposure (uses same scoring as US)
uv run python score.py --pages uk/pages --output uk/scores.json

# 4. Build frontend data
uv run python uk/build_site_data.py
```

## Output Files

| File | Description |
|------|-------------|
| `uk/ashe_table14.xlsx` | Raw ASHE data (cached) |
| `uk/soc2020_structure.xlsx` | Raw SOC classification (cached) |
| `uk/occupations.json` | Master list of UK occupations |
| `uk/occupations.csv` | Structured stats (pay, jobs, SOC code) |
| `uk/pages/*.md` | Markdown descriptions for LLM scoring |
| `uk/scores.json` | AI exposure scores |
| `site/data_uk.json` | Frontend-ready merged data |

## Notes

- ASHE reports employment in thousands — the parser multiplies by 1000
- Pay is in GBP (£), not USD
- UK doesn't have a direct equivalent to BLS "outlook" (growth projections) — that field is omitted
- Education requirements are not in ASHE — could be added from a separate source later
- SOC 2020 has ~370 4-digit unit groups vs BLS's 342 detailed occupations
