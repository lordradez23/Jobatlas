"""
Build UK site data by merging occupations.csv with scores.

Reads uk/occupations.csv and uk/scores.json (if available).
Writes site/data_uk.json.

Usage:
    uv run python uk/build_site_data.py
"""

import csv
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)


def main():
    csv_path = os.path.join(BASE_DIR, "occupations.csv")
    scores_path = os.path.join(BASE_DIR, "scores.json")
    output_path = os.path.join(ROOT_DIR, "site", "data_uk.json")

    if not os.path.exists(csv_path):
        print("ERROR: uk/occupations.csv not found. Run uk/parse_data.py first.")
        return

    # Load scores if available
    scores = {}
    if os.path.exists(scores_path):
        with open(scores_path) as f:
            for entry in json.load(f):
                scores[entry["slug"]] = entry
        print(f"Loaded {len(scores)} scores")
    else:
        print("No scores.json found — building without AI exposure data")

    # Load CSV
    with open(csv_path) as f:
        rows = list(csv.DictReader(f))

    # Merge
    data = []
    for row in rows:
        slug = row["slug"]
        score = scores.get(slug, {})
        pay = int(row["median_pay_annual"]) if row["median_pay_annual"] else None
        jobs = int(row["num_jobs"]) if row["num_jobs"] else None

        # Skip occupations with no employment data (can't size the treemap)
        if not jobs:
            continue

        data.append({
            "title": row["title"],
            "slug": slug,
            "category": row["category"],
            "pay": pay,
            "jobs": jobs,
            "education": None,  # ASHE doesn't include education requirements
            "exposure": score.get("exposure"),
            "exposure_rationale": score.get("rationale"),
            "country": "UK",
            "currency": "GBP",
        })

    os.makedirs(os.path.join(ROOT_DIR, "site"), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f)

    total_jobs = sum(d["jobs"] for d in data if d["jobs"])
    print(f"Wrote {len(data)} occupations to site/data_uk.json")
    print(f"Total jobs represented: {total_jobs:,}")


if __name__ == "__main__":
    main()
