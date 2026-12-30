"""
Step 1 of 2: turn the big public source files into small Westchester extracts.

You only need to run this when a source publishes a new year. Step 2
(build.py) works from the extracts saved in data/raw, so the dashboard can be
rebuilt without downloading anything.

What it does
    1. Downloads each source file listed in SOURCES into downloads/ (skipped if
       the file is already there). The folder is not saved to GitHub because
       the state files are over a gigabyte each.
    2. Reads the Access databases with mdb-export (from the free mdbtools
       package: `brew install mdbtools` on a Mac).
    3. Keeps only the rows for Westchester school districts, the county and
       the state, and writes them to data/raw as CSV files.

Usage
    python pipeline/extract_sources.py              # use files already in downloads/
    python pipeline/extract_sources.py --download   # fetch anything missing first

The domestic violence workbook is the one file that cannot be fetched by a
script, because the state's site only hands out its address from a search
form. The steps are in data/raw/README.md.
"""
from __future__ import annotations

import argparse
import collections
import csv
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DL = ROOT / "downloads"
RAW = ROOT / "data" / "raw"

WESTCHESTER_COUNTY = "000066000000"   # NYSED code for the county total
NEW_YORK_STATE = "111111111111"       # NYSED code for all public schools
ACS = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF"
NYSED = "https://data.nysed.gov/files"

# file name in downloads/  ->  where it comes from
SOURCES = {
    "SRC2026.zip": f"{NYSED}/essa/25-26/SRC2026.zip",                 # grade 3 English, spring 2026
    "SRC2025.zip": f"{NYSED}/essa/24-25/SRC2025.zip",                 # spending per student, 2024-25
    "gradrate2025.zip": f"{NYSED}/gradrate/24-25/gradrate.zip",       # graduation, class of 2025
    "STUDED2025.zip": f"{NYSED}/studed/24-25/STUDED2025.zip",         # suspensions, 2022-23 to 2024-25
    "STUDED2023.zip": f"{NYSED}/studed/22-23/STUDED2023.zip",         # suspensions, 2020-21 to 2022-23
    "APIB25.zip": f"{NYSED}/apib/2425/APIB25.zip",                    # AP exams, 2024-25
    "ENROLLMENT_2026.zip": f"{NYSED}/enrollment/25-26/ENROLLMENT_2026.zip",
    "ny2020.pl.zip": "https://www2.census.gov/programs-surveys/decennial/2020/data/"
                     "01-Redistricting_File--PL_94-171/New_York/ny2020.pl.zip",
    "Geos20245YR.txt": f"{ACS}/documentation/Geos20245YR.txt",
    **{f"acsdt5y2024-{t}.dat": f"{ACS}/data/5YRData/acsdt5y2024-{t}.dat"
       for t in ("b19013", "b19013b", "b19013d", "b19013h", "b19013i",
                 "b17001", "b17001b", "b17001d", "b17001h", "b17001i", "b01003",
                 "b11001", "b11001b", "b11001d", "b11001h", "b11001i")},
}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def download_missing() -> None:
    DL.mkdir(exist_ok=True)
    for name, url in SOURCES.items():
        target = DL / name
        if target.exists():
            continue
        print(f"downloading {name} ...")
        urllib.request.urlretrieve(url, target)


def unzip_member(zip_name: str, wanted_suffix: str, contains: str = "") -> Path:
    """Unpack the one file we need from a zip and return its path."""
    with zipfile.ZipFile(DL / zip_name) as z:
        names = [n for n in z.namelist() if n.lower().endswith(wanted_suffix) and contains.lower() in n.lower()]
        if not names:
            raise SystemExit(f"{zip_name}: nothing ending in {wanted_suffix!r} containing {contains!r}")
        out = DL / Path(names[0]).name
        if not out.exists():
            z.extract(names[0], DL)
            (DL / names[0]).rename(out)
        return out


def mdb_rows(db: Path, table: str):
    """Stream one table of an Access database as dictionaries."""
    proc = subprocess.Popen(["mdb-export", str(db), table], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    reader = csv.DictReader(proc.stdout)
    for row in reader:
        yield {k.upper(): (v or "").strip() for k, v in row.items()}
    proc.wait()
    if proc.returncode:
        raise SystemExit(f"mdb-export failed on {db.name} / {table}")


def is_westchester(code: str) -> bool:
    """District-level codes start with 66 (the county) and end in 0000."""
    return (code.startswith("66") and code.endswith("0000")) or code in (WESTCHESTER_COUNTY, NEW_YORK_STATE)


def write(name: str, rows: list[dict], columns: list[str]) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  {name}: {len(rows):,} rows")


RACE_GROUPS_NYSED = {
    "All Students": "all",
    "Asian or Native Hawaiian/Other Pacific Islander": "asian", "Asian/Pacific Islander": "asian",
    "Black or African American": "black", "Black": "black",
    "Hispanic or Latino": "hispanic", "Hispanic": "hispanic",
    "White": "white",
}


# --------------------------------------------------------------------------
# New York State Education Department
# --------------------------------------------------------------------------
def extract_grade3() -> None:
    db = unzip_member("SRC2026.zip", ".mdb")
    rows = []
    for r in mdb_rows(db, "Annual EM ELA"):
        if r["ASSESSMENT_NAME"] == "ELA3" and is_westchester(r["ENTITY_CD"]) and r["SUBGROUP_NAME"] in RACE_GROUPS_NYSED:
            r["GROUP"] = RACE_GROUPS_NYSED[r["SUBGROUP_NAME"]]
            rows.append(r)
    write("nysed_grade3_english.csv", rows,
          ["ENTITY_CD", "ENTITY_NAME", "YEAR", "GROUP", "SUBGROUP_NAME", "TOTAL_COUNT", "NUM_TESTED", "NUM_PROF", "PER_PROF"])


def extract_graduation() -> None:
    db = unzip_member("gradrate2025.zip", ".mdb")
    rows = []
    for r in mdb_rows(db, "GRAD_RATE_AND_OUTCOMES_2025"):
        if (r["AGGREGATION_TYPE"] in ("District", "County", "Statewide") and is_westchester(r["AGGREGATION_CODE"])
                and r["MEMBERSHIP_DESC"] == "2021 Total Cohort - 4 Year Outcome - August 2025"
                and r["SUBGROUP_NAME"] in RACE_GROUPS_NYSED):
            r["GROUP"] = RACE_GROUPS_NYSED[r["SUBGROUP_NAME"]]
            rows.append(r)
    write("nysed_graduation.csv", rows,
          ["AGGREGATION_CODE", "AGGREGATION_NAME", "REPORT_SCHOOL_YEAR", "MEMBERSHIP_DESC", "GROUP", "SUBGROUP_NAME",
           "ENROLL_CNT", "GRAD_CNT", "GRAD_PCT"])


def extract_suspensions() -> None:
    seen, rows = set(), []
    for zip_name in ("STUDED2025.zip", "STUDED2023.zip"):       # newest first, so it wins where years overlap
        db = unzip_member(zip_name, ".mdb")
        for r in mdb_rows(db, "Suspensions"):
            key = (r["ENTITY_CD"], r["YEAR"])
            if is_westchester(r["ENTITY_CD"]) and key not in seen:
                seen.add(key)
                r["SOURCE_FILE"] = zip_name
                rows.append(r)
    rows.sort(key=lambda r: (r["ENTITY_CD"], r["YEAR"]))
    write("nysed_suspensions.csv", rows,
          ["ENTITY_CD", "ENTITY_NAME", "YEAR", "NUM_SUSPENSIONS", "PER_SUSPENSIONS", "DATA_REPORTED", "SOURCE_FILE"])


def extract_spending() -> None:
    db = unzip_member("SRC2025.zip", ".mdb")
    rows = [r for r in mdb_rows(db, "Expenditures per Pupil") if is_westchester(r["ENTITY_CD"])]
    write("nysed_spending_per_student.csv", rows,
          ["ENTITY_CD", "ENTITY_NAME", "YEAR", "PUPIL_COUNT_TOT", "FEDERAL_EXP", "STATE_LOCAL_EXP",
           "FED_STATE_LOCAL_EXP", "PER_FED_STATE_LOCAL_EXP", "DATA_REPORTED_ENR", "DATA_REPORTED_EXP"])


def extract_ap() -> None:
    db = unzip_member("APIB25.zip", ".accdb", contains="Assessment")
    rows = []
    for r in mdb_rows(db, "AP_IB_ASSESMENT_2025"):                # the table name is misspelled in the state's file
        if (r["APIB_IND"] == "AP" and r["AGGREGATION_TYPE"] in ("District", "County", "Statewide")
                and (r["COUNTY_NAME"].upper().startswith("WESTCHESTER") or r["AGGREGATION_TYPE"] == "Statewide")
                and r["SUBGROUP_NAME"] in RACE_GROUPS_NYSED):
            r["GROUP"] = RACE_GROUPS_NYSED[r["SUBGROUP_NAME"]]
            rows.append(r)
    write("nysed_ap_exams.csv", rows,
          ["AGGREGATION_TYPE", "AGGREGATION_CODE", "AGGREGATION_NAME", "LEA_BEDS", "REPORT_SCHOOL_YEAR", "GROUP",
           "SUBGROUP_NAME", "ITEM_DESC", "GRADE_LEVEL", "TESTED_STUDENT_CNT", "PROFICIENT_STUDENT_CNT",
           "LEVEL1_CNT", "LEVEL2_CNT", "LEVEL3_CNT", "LEVEL4_CNT", "LEVEL5_CNT"])


def extract_enrollment() -> None:
    db = unzip_member("ENROLLMENT_2026.zip", ".mdb")
    rows = [r for r in mdb_rows(db, "BEDS Day Enrollment") if is_westchester(r["ENTITY_CD"])]
    write("nysed_enrollment.csv", rows, ["ENTITY_CD", "ENTITY_NAME", "YEAR", "K12"])


# --------------------------------------------------------------------------
# U.S. Census Bureau
# --------------------------------------------------------------------------
def census_geo_ids() -> dict[str, str]:
    """Census codes we keep: the 40 districts, Westchester County and New York State."""
    ids = {"0500000US36119": "Westchester County", "0400000US36": "New York State"}
    with open(ROOT / "pipeline" / "districts.csv", newline="", encoding="utf-8") as f:
        for d in csv.DictReader(f):
            ids[d["census_geo_id"]] = d["name"]
    return ids


def extract_acs() -> None:
    keep = census_geo_ids()
    rows = []
    for path in sorted(DL.glob("acsdt5y2024-*.dat")):
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f, delimiter="|")
            header = next(reader)
            for line in reader:
                if line[0] in keep:
                    for col, value in zip(header[1:], line[1:]):
                        rows.append({"geo_id": line[0], "name": keep[line[0]], "cell": col, "value": value})
    found = {r["geo_id"] for r in rows}
    missing = set(keep) - found
    if missing:
        raise SystemExit(f"Census rows not found for: {sorted(missing)}")
    write("census_acs_2020_2024.csv", rows, ["geo_id", "name", "cell", "value"])


def extract_blocks() -> None:
    """2020 Census population, counted by police area and school district.

    Each census block sits in exactly one town, one village or city (or none)
    and one school district. Adding up block populations tells us how many
    people of each police department's area live in each school district.
    """
    geo = unzip_member("ny2020.pl.zip", "geo2020.pl")
    places, towns, counts = {}, {}, collections.Counter()
    with open(geo, encoding="latin-1") as f:
        for line in f:
            p = line.rstrip("\n").split("|")
            level, county, town, place, place_class = p[2], p[14], p[17], p[29], p[30]
            if level == "160":
                places[place] = p[-10]
            elif level == "060" and county == "119":
                towns[town] = p[-10]
            elif level == "750" and county in ("119", "079"):         # Westchester, and Putnam for districts that cross the line
                incorporated = place if place_class.startswith("C") else ""   # C = village or city; U = unincorporated hamlet
                counts[(county, town, incorporated, p[-15])] += int(p[-7])
    rows = [{"county_fips": c, "town_fips": t, "town": towns.get(t, "Putnam County"), "place_fips": pl,
             "village_or_city": places.get(pl, ""), "census_district_id": "9700000US36" + sd if sd != "99999" else "",
             "population_2020": n}
            for (c, t, pl, sd), n in sorted(counts.items()) if n]
    write("census_2020_population_by_police_area_and_district.csv", rows,
          ["county_fips", "town_fips", "town", "place_fips", "village_or_city", "census_district_id", "population_2020"])


# --------------------------------------------------------------------------
# New York State Division of Criminal Justice Services
# --------------------------------------------------------------------------
def extract_domestic_violence() -> None:
    """Victims reported by each police agency, from the workbooks in data/raw/dcjs."""
    import openpyxl
    import xlrd

    def sheet_rows(path: Path):
        if path.suffix == ".xlsx":
            for row in openpyxl.load_workbook(path, data_only=True).worksheets[0].iter_rows(values_only=True):
                yield [c for c in row if c not in (None, "")]
        else:
            sheet = xlrd.open_workbook(path).sheet_by_index(0)
            for i in range(sheet.nrows):
                yield [c for c in sheet.row_values(i) if c not in (None, "")]

    rows = []
    for path in sorted((RAW / "dcjs").glob("westchester-DV*.xls*")):
        year = re.search(r"DV(\d{4})", path.name).group(1)
        agency, as_of = None, ""
        for cells in sheet_rows(path):
            if not cells:
                continue
            if isinstance(cells[0], str) and "as of" in cells[0]:
                as_of = cells[0].split("as of")[1].strip(" )")
            if isinstance(cells[0], str) and len(cells) >= 7 and cells[1] == "Agg Assault":
                agency = cells[0].strip()                       # an agency's block starts on its first offense row
            if cells[0] == "Total" and agency:
                rows.append({"year": year, "agency": agency, "intimate_partner_victims": int(cells[3]),
                             "other_family_victims": int(cells[4]), "victims": int(cells[5]), "state_file_as_of": as_of})
                agency = None
    write("dcjs_domestic_violence_by_agency.csv", rows,
          ["year", "agency", "intimate_partner_victims", "other_family_victims", "victims", "state_file_as_of"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--download", action="store_true", help="fetch any source file missing from downloads/")
    args = ap.parse_args()
    if args.download:
        download_missing()
    missing = [n for n in SOURCES if not (DL / n).exists()]
    if missing:
        sys.exit("Missing from downloads/: " + ", ".join(missing) + "\nRun again with --download.")
    print("Writing extracts to data/raw")
    extract_grade3()
    extract_graduation()
    extract_suspensions()
    extract_spending()
    extract_ap()
    extract_enrollment()
    extract_acs()
    extract_blocks()
    extract_domestic_violence()


if __name__ == "__main__":
    main()
