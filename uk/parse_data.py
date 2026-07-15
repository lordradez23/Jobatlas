"""
Parse UK ONS data into structured occupation data.

Reads:
- ashe_table14.xlsx (pay + employment by SOC 2020 4-digit code)
- soc2020_structure.xlsx (occupation titles, descriptions, hierarchy)

Produces:
- uk/occupations.json (master list)
- uk/occupations.csv (structured stats)
- uk/pages/*.md (Markdown descriptions for LLM scoring)

Usage:
    uv run python uk/parse_data.py
"""

import csv
import json
import os
import re

try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl required. Run: uv add openpyxl")
    exit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def slugify(title):
    """Convert title to URL-friendly slug."""
    s = title.lower()
    s = re.sub(r'[^a-z0-9\s-]', '', s)
    s = re.sub(r'[\s]+', '-', s)
    s = re.sub(r'-+', '-', s)
    return s.strip('-')


def parse_soc_structure():
    """Parse SOC 2020 structure file to get occupation titles and descriptions."""
    path = os.path.join(BASE_DIR, "soc2020_structure.xlsx")
    if not os.path.exists(path):
        print(f"  ERROR: {path} not found. Run fetch_data.py first.")
        return {}

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)

    occupations = {}  # soc_code -> {title, description, group}

    # Try to find the sheet with unit group descriptions
    target_sheet = None
    for name in wb.sheetnames:
        lower = name.lower()
        if "unit" in lower or "4 digit" in lower or "structure" in lower:
            target_sheet = name
            break

    if not target_sheet:
        # Fall back to first sheet
        target_sheet = wb.sheetnames[0]

    print(f"  Reading SOC structure from sheet: '{target_sheet}'")
    ws = wb[target_sheet]

    # Find header row and column indices
    header_row = None
    col_map = {}
    for row in ws.iter_rows(min_row=1, max_row=20):
        for cell in row:
            if cell.value and isinstance(cell.value, str):
                val = cell.value.strip().lower()
                if "soc" in val and "code" in val:
                    col_map["code"] = cell.column - 1
                    header_row = cell.row
                elif val in ("title", "unit group title", "group title"):
                    col_map["title"] = cell.column - 1
                elif "description" in val or "task" in val:
                    col_map["description"] = cell.column - 1
        if header_row:
            break

    if not header_row or "code" not in col_map or "title" not in col_map:
        # Try a simpler approach: assume columns A=code, B=title, C=description
        print("  Using fallback column mapping (A=code, B=title, C=description)")
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            code = str(row[0]).strip()
            # 4-digit SOC codes only
            if re.match(r'^\d{4}$', code):
                title = str(row[1]).strip() if len(row) > 1 and row[1] else ""
                desc = str(row[2]).strip() if len(row) > 2 and row[2] else ""
                if title:
                    occupations[code] = {
                        "code": code,
                        "title": title,
                        "description": desc,
                    }
    else:
        print(f"  Found headers at row {header_row}: {col_map}")
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            if not row:
                continue
            code_idx = col_map.get("code", 0)
            title_idx = col_map.get("title", 1)
            desc_idx = col_map.get("description", 2)

            code = str(row[code_idx]).strip() if len(row) > code_idx and row[code_idx] else ""
            if not re.match(r'^\d{4}$', code):
                continue

            title = str(row[title_idx]).strip() if len(row) > title_idx and row[title_idx] else ""
            desc = str(row[desc_idx]).strip() if len(row) > desc_idx and row[desc_idx] else ""

            if title:
                occupations[code] = {
                    "code": code,
                    "title": title,
                    "description": desc,
                }

    wb.close()
    print(f"  Parsed {len(occupations)} SOC 2020 unit groups")
    return occupations


def parse_ashe_data():
    """Parse ASHE Table 14 for pay and employment data by SOC code."""
    path = os.path.join(BASE_DIR, "ashe_table14.xlsx")
    if not os.path.exists(path):
        print(f"  ERROR: {path} not found. Run fetch_data.py first.")
        return {}

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)

    # ASHE Table 14 has multiple tabs. We want the "All" tab with annual pay
    # Common sheet names: "All", "Annual pay - Gross", "Table 14.5a"
    target_sheet = None
    for name in wb.sheetnames:
        lower = name.lower()
        if "all" in lower and "annual" in lower:
            target_sheet = name
            break
        if "14.5" in lower or "annual" in lower:
            target_sheet = name
            break

    if not target_sheet:
        # Try sheets that look like data sheets
        for name in wb.sheetnames:
            if "note" not in name.lower() and "content" not in name.lower():
                target_sheet = name
                break

    if not target_sheet:
        target_sheet = wb.sheetnames[0]

    print(f"  Reading ASHE data from sheet: '{target_sheet}'")
    ws = wb[target_sheet]

    pay_data = {}  # soc_code -> {median_pay, jobs}

    # Find the header row (look for "Code" or "SOC" in first 15 rows)
    header_row = None
    code_col = None
    title_col = None
    median_col = None
    jobs_col = None

    for row_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=20), start=1):
        for cell in row:
            if cell.value and isinstance(cell.value, str):
                val = cell.value.strip().lower()
                if val in ("code", "soc code", "soc 2020 code", "description"):
                    if "code" in val:
                        code_col = cell.column - 1
                        header_row = row_idx
                elif "median" in val:
                    median_col = cell.column - 1
                elif val in ("number", "jobs", "number of jobs", "employees"):
                    jobs_col = cell.column - 1
        if header_row:
            break

    if not header_row:
        print("  WARNING: Could not find ASHE header row, trying positional parsing")
        # Attempt positional: iterate and look for 4-digit codes
        for row in ws.iter_rows(min_row=5, values_only=True):
            if not row or not row[0]:
                continue
            code = str(row[0]).strip()
            if re.match(r'^\d{4}$', code):
                median = row[2] if len(row) > 2 else None
                jobs = row[1] if len(row) > 1 else None
                if median and isinstance(median, (int, float)):
                    pay_data[code] = {
                        "median_pay_annual": int(median),
                        "num_jobs": int(jobs * 1000) if jobs and isinstance(jobs, (int, float)) else None,
                    }
    else:
        print(f"  Found headers at row {header_row}: code_col={code_col}, median_col={median_col}, jobs_col={jobs_col}")
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            if not row:
                continue
            code = str(row[code_col]).strip() if code_col is not None and len(row) > code_col and row[code_col] else ""
            if not re.match(r'^\d{4}$', code):
                continue

            median = None
            if median_col is not None and len(row) > median_col:
                val = row[median_col]
                if isinstance(val, (int, float)):
                    median = int(val)

            jobs = None
            if jobs_col is not None and len(row) > jobs_col:
                val = row[jobs_col]
                if isinstance(val, (int, float)):
                    jobs = int(val * 1000)  # ASHE reports in thousands

            if median or jobs:
                pay_data[code] = {
                    "median_pay_annual": median,
                    "num_jobs": jobs,
                }

    wb.close()
    print(f"  Parsed pay/employment data for {len(pay_data)} SOC codes")
    return pay_data


def get_major_group(code):
    """Map 4-digit SOC code to major group name."""
    major = int(code[0])
    groups = {
        1: "Managers, Directors and Senior Officials",
        2: "Professional Occupations",
        3: "Associate Professional and Technical",
        4: "Administrative and Secretarial",
        5: "Skilled Trades",
        6: "Caring, Leisure and Other Services",
        7: "Sales and Customer Service",
        8: "Process, Plant and Machine Operatives",
        9: "Elementary Occupations",
    }
    return groups.get(major, "Other")


def generate_markdown(occ, pay_info):
    """Generate a Markdown description for LLM scoring."""
    lines = []
    lines.append(f"# {occ['title']}")
    lines.append("")
    lines.append(f"**SOC 2020 Code:** {occ['code']}")
    lines.append(f"**Category:** {get_major_group(occ['code'])}")
    lines.append("")

    if occ.get("description"):
        lines.append("## Description")
        lines.append("")
        lines.append(occ["description"])
        lines.append("")

    if pay_info:
        lines.append("## Key Statistics (UK)")
        lines.append("")
        if pay_info.get("median_pay_annual"):
            lines.append(f"- **Median annual pay:** £{pay_info['median_pay_annual']:,}")
        if pay_info.get("num_jobs"):
            lines.append(f"- **Number of jobs:** {pay_info['num_jobs']:,}")
        lines.append("")

    lines.append(f"**Country:** United Kingdom")
    lines.append(f"**Source:** ONS Annual Survey of Hours and Earnings (ASHE) 2024")
    lines.append("")

    return "\n".join(lines)


def main():
    print("Parsing UK occupation data...\n")

    # Parse both sources
    soc_data = parse_soc_structure()
    ashe_data = parse_ashe_data()

    if not soc_data:
        print("\nERROR: No SOC structure data. Cannot proceed.")
        print("Make sure soc2020_structure.xlsx exists in uk/")
        return

    # Merge: use SOC structure as the master list, enrich with ASHE pay data
    occupations = []
    for code, occ in sorted(soc_data.items()):
        pay_info = ashe_data.get(code, {})
        slug = slugify(occ["title"])

        occupations.append({
            "title": occ["title"],
            "slug": slug,
            "code": code,
            "category": get_major_group(code),
            "description": occ.get("description", ""),
            "median_pay_annual": pay_info.get("median_pay_annual"),
            "num_jobs": pay_info.get("num_jobs"),
        })

    # Write occupations.json (master list)
    json_path = os.path.join(BASE_DIR, "occupations.json")
    with open(json_path, "w") as f:
        json.dump(occupations, f, indent=2)
    print(f"\nWrote {len(occupations)} occupations to uk/occupations.json")

    # Write occupations.csv
    csv_path = os.path.join(BASE_DIR, "occupations.csv")
    fieldnames = [
        "title", "category", "slug", "soc_code",
        "median_pay_annual", "num_jobs", "country",
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for occ in occupations:
            writer.writerow({
                "title": occ["title"],
                "category": occ["category"],
                "slug": occ["slug"],
                "soc_code": occ["code"],
                "median_pay_annual": occ["median_pay_annual"] or "",
                "num_jobs": occ["num_jobs"] or "",
                "country": "UK",
            })
    print(f"Wrote {len(occupations)} rows to uk/occupations.csv")

    # Generate Markdown pages for LLM scoring
    pages_dir = os.path.join(BASE_DIR, "pages")
    os.makedirs(pages_dir, exist_ok=True)
    pages_written = 0
    for occ in occupations:
        pay_info = ashe_data.get(occ["code"], {})
        md = generate_markdown(occ, pay_info)
        md_path = os.path.join(pages_dir, f"{occ['slug']}.md")
        with open(md_path, "w") as f:
            f.write(md)
        pages_written += 1

    print(f"Wrote {pages_written} Markdown pages to uk/pages/")

    # Summary
    with_pay = sum(1 for o in occupations if o["median_pay_annual"])
    with_jobs = sum(1 for o in occupations if o["num_jobs"])
    total_jobs = sum(o["num_jobs"] for o in occupations if o["num_jobs"])
    print(f"\nSummary:")
    print(f"  Total occupations: {len(occupations)}")
    print(f"  With pay data: {with_pay}")
    print(f"  With employment data: {with_jobs}")
    if total_jobs:
        print(f"  Total jobs represented: {total_jobs:,}")

    print(f"\nNext step: uv run python score.py --pages uk/pages --output uk/scores.json")


if __name__ == "__main__":
    main()
