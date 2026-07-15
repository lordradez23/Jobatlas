"""
Fetch UK occupation data from ONS sources.

Downloads:
1. ASHE Table 14 (pay by SOC 2020 4-digit occupation)
2. SOC 2020 classification structure (titles + descriptions)

Usage:
    uv run python uk/fetch_data.py
"""

import os
import httpx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ASHE Table 14.5a: Annual pay by 4-digit SOC 2020 (all employees)
# This is the most recent provisional release
ASHE_URL = "https://www.ons.gov.uk/file?uri=/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/occupation4LDigitsoc2020LAshetable14/2024provisional/table142024provisional.xlsx"

# SOC 2020 classification structure (Excel with codes, titles, descriptions)
SOC_URL = "https://www.ons.gov.uk/file?uri=/methodology/classificationsandstandards/standardoccupationalclassificationsoc/soc2020/soc2020volume2codingrulesandconventions/soc2020volume2thecodingindexandcodingprocedures.xlsx"

# Fallback: SOC 2020 structure from the coding index
SOC_STRUCTURE_URL = "https://www.ons.gov.uk/file?uri=/methodology/classificationsandstandards/standardoccupationalclassificationsoc/soc2020/soc2020volume1structureanddescriptionsofunitgroups/soc2020volume1structureanddescriptionsofunitgroupsv5.xlsx"


def download(url, filename):
    """Download a file if not already cached."""
    path = os.path.join(BASE_DIR, filename)
    if os.path.exists(path):
        print(f"  CACHED: {filename}")
        return path

    print(f"  Downloading: {filename}...", end=" ", flush=True)
    try:
        with httpx.Client(follow_redirects=True, timeout=60) as client:
            resp = client.get(url)
            resp.raise_for_status()
            with open(path, "wb") as f:
                f.write(resp.content)
            print(f"OK ({len(resp.content):,} bytes)")
    except Exception as e:
        print(f"FAILED: {e}")
        return None
    return path


def main():
    print("Fetching UK occupation data from ONS...\n")

    # Download ASHE pay data
    ashe_path = download(ASHE_URL, "ashe_table14.xlsx")

    # Download SOC 2020 structure
    soc_path = download(SOC_STRUCTURE_URL, "soc2020_structure.xlsx")

    print("\nDone. Files saved to uk/")
    if ashe_path:
        print(f"  ASHE data: {ashe_path}")
    if soc_path:
        print(f"  SOC structure: {soc_path}")
    print("\nNext step: uv run python uk/parse_data.py")


if __name__ == "__main__":
    main()
