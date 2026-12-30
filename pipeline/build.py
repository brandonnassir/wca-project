"""
Step 2 of 2: build the dashboard from the extracts in data/raw.

    python pipeline/build.py

Reads   data/raw/*.csv, pipeline/districts.csv, pipeline/police_areas.csv
Writes  data/processed/districts.csv        one row per district, every figure
        data/processed/correlations.csv     every link the dashboard reports
        data/processed/dashboard_data.json  the same, as the page reads it
        docs/index.html                     the finished dashboard page

Every rule that decides whether a figure is shown lives in the RULES block
below, with its reason. Nothing is typed in by hand anywhere else.

Needs pandas, numpy and scipy.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"

COUNTY_NYSED, STATE_NYSED = "000066000000", "111111111111"
COUNTY_CENSUS, STATE_CENSUS = "0500000US36119", "0400000US36"

# --------------------------------------------------------------------------
# RULES: when a figure is shown, and why
# --------------------------------------------------------------------------
RULES = {
    # Census figures for one racial or ethnic group come from a sample survey.
    # In a small district a group can be a few dozen households, and the
    # estimate swings wildly from year to year. These floors keep those out.
    "census_group_min_households": 100,
    "census_group_min_children": 100,
    "census_income_max_relative_error": 0.40,      # margin of error (as a standard error) over the estimate
    "census_poverty_max_margin_points": 10.0,      # 90% margin of error, in percentage points
    # The state hides results for fewer than 5 students. Rates built on a
    # handful of students still jump around, so groups under 10 are left out.
    "school_group_min_students": 10,
    "ap_min_scored_exams": 10,
    # A district that reports no suspensions right after reporting many has
    # almost certainly not reported, not stopped suspending. (This is what
    # happened to Mount Vernon in 2021-22.)
    "suspension_zero_is_missing_if_previous_year_at_least": 20,
    # Police departments do not line up with school districts. A district gets
    # a domestic violence estimate only when departments that publish their own
    # numbers cover at least this share of its residents.
    "domestic_violence_min_coverage": 0.75,
    # A link is called "clear" when it would be unlikely to appear by chance.
    "significance_level": 0.05,
}

TOP_CODE = 250001          # the Census reports any median above $250,000 as 250,001
GROUPS = {
    "all": {"label": "Everyone", "census": ""},
    "asian": {"label": "Asian", "census": "D"},
    "black": {"label": "Black", "census": "B"},
    "hispanic": {"label": "Hispanic or Latino", "census": "I"},
    "white": {"label": "White", "census": "H"},
}

FACTORS = {
    "income": {
        "label": "Median household income", "short": "Income", "noun": "household income", "unit": "dollars", "by_group": True,
        "period": "2020\u201324", "source": "U.S. Census Bureau, American Community Survey 5-year estimates",
        "definition": "The income of the household in the middle: half of households in the district earn more and half earn less. "
                      "The Census does not report medians above $250,000, so the five highest-income districts all show as \u201c$250,000 or more\u201d.",
    },
    "child_poverty": {
        "label": "Children living in poverty", "short": "Child poverty", "noun": "child poverty", "unit": "percent", "by_group": True,
        "period": "2020\u201324", "source": "U.S. Census Bureau, American Community Survey 5-year estimates",
        "definition": "The share of children under 18 whose family income is below the federal poverty line, "
                      "which was about $31,800 for two adults and two children in 2024.",
    },
    "domestic_violence": {
        "label": "Reported domestic violence victims per 10,000 residents", "short": "Domestic violence", "noun": "reported domestic violence",
        "unit": "per10k", "by_group": False,
        "period": "2025", "source": "New York State Division of Criminal Justice Services",
        "definition": "Victims of domestic violence reported by police, for every 10,000 residents. Police departments report these, "
                      "and their areas do not match school districts, so each district\u2019s figure is an estimate. "
                      "Departments also differ a lot in what they report: New Rochelle reported 7 victims in 2022 and 248 in 2025.",
    },
    "spending": {
        "label": "Spending per student", "short": "Spending per student", "noun": "spending per student", "unit": "dollars", "by_group": False,
        "period": "2024\u201325", "source": "New York State Education Department",
        "definition": "Everything the district spent from federal, state and local money, divided by its number of students.",
    },
}
OUTCOMES = {
    "grade3": {
        "label": "Grade 3 English", "short": "Grade 3 English", "unit": "percent", "by_group": True, "higher_is": "better",
        "noun": "grade 3 English scores", "long": "Third graders meeting the state English standard",
        "period": "spring 2026", "source": "New York State Education Department",
        "definition": "The share of third graders who met or beat the state standard on the English language arts test (levels 3 and 4).",
    },
    "graduation": {
        "label": "Graduation rate", "short": "Graduation rate", "unit": "percent", "by_group": True, "higher_is": "better",
        "noun": "graduation rates", "long": "Students graduating in four years",
        "period": "class of 2025", "source": "New York State Education Department",
        "definition": "The share of students who started ninth grade in 2021 and graduated by August 2025.",
    },
    "suspensions": {
        "label": "Suspension rate", "short": "Suspension rate", "unit": "percent", "by_group": False, "higher_is": "worse",
        "noun": "suspension rates", "long": "Students suspended at least once",
        "period": "2024\u201325", "source": "New York State Education Department",
        "definition": "The share of students suspended out of school for at least one full day during the year.",
    },
    "ap": {
        "label": "AP exam scores", "short": "AP exam score", "unit": "score", "by_group": True, "higher_is": "better",
        "noun": "AP exam scores", "long": "Average AP exam score",
        "period": "2024\u201325", "source": "New York State Education Department",
        "definition": "The average score on Advanced Placement exams, which are graded 1 to 5. A 3 or higher usually earns college credit. "
                      "Only students who took an exam are counted, and districts differ in how many do.",
    },
}
MEASURES = {**FACTORS, **OUTCOMES}


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def number(text) -> float | None:
    """Turn '1,234', '98%' or '   27' into a number; anything else (s, -, blank) into None."""
    if text is None:
        return None
    t = str(text).replace(",", "").replace("%", "").replace("$", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def sig(x: float, digits: int) -> float:
    """Round to a number of significant digits, so two computers give the same file."""
    return float(f"{x:.{digits}g}")


def cell(value=None, why: str | None = None, **extra) -> dict:
    """One figure for one district: a value, or the reason there isn't one."""
    out = {"v": None if value is None else round(float(value), 4)}
    if why:
        out["why"] = why
    out.update({k: v for k, v in extra.items() if v is not None})
    return out


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(RAW / name, dtype=str).fillna("")


# --------------------------------------------------------------------------
# Census: income and child poverty
# --------------------------------------------------------------------------
CHILD_BELOW = [4, 5, 6, 7, 8, 9, 18, 19, 20, 21, 22, 23]          # B17001 cells: under 18, below the poverty line
CHILD_ABOVE = [33, 34, 35, 36, 37, 38, 47, 48, 49, 50, 51, 52]    # under 18, at or above it


def load_census() -> dict[str, dict[str, float]]:
    table: dict[str, dict[str, float]] = {}
    with open(RAW / "census_acs_2020_2024.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            table.setdefault(row["geo_id"], {})[row["cell"]] = float(row["value"]) if row["value"] not in ("", "null") else float("nan")
    return table


def census_income(geo: dict, group: str) -> dict:
    sfx = GROUPS[group]["census"]
    est, moe = geo.get(f"B19013{sfx}_E001", float("nan")), geo.get(f"B19013{sfx}_M001", float("nan"))
    households = geo.get(f"B11001{sfx}_E001", float("nan"))
    if not est > 0:                                             # the Census publishes a negative code when it has no estimate
        return cell(why="too_few")
    if group != "all":
        if not households >= RULES["census_group_min_households"]:
            return cell(why="too_few")
        if est != TOP_CODE and not (moe > 0 and (moe / 1.645) / est <= RULES["census_income_max_relative_error"]):
            return cell(why="too_few")
    return cell(est, topcoded=True if est == TOP_CODE else None, moe=round(moe) if moe > 0 else None)


def census_child_poverty(geo: dict, group: str) -> dict:
    sfx = GROUPS[group]["census"]

    def total(cells):
        est = sum(geo.get(f"B17001{sfx}_E{c:03d}", float("nan")) for c in cells)
        moe = math.sqrt(sum(geo.get(f"B17001{sfx}_M{c:03d}", float("nan")) ** 2 for c in cells))
        return est, moe

    below, below_moe = total(CHILD_BELOW)
    children, children_moe = total(CHILD_BELOW + CHILD_ABOVE)
    if not children > 0:
        return cell(why="too_few")
    share = below / children
    inside = below_moe ** 2 - share ** 2 * children_moe ** 2    # Census Bureau formula for the margin of error of a share
    margin = math.sqrt(inside if inside > 0 else below_moe ** 2 + share ** 2 * children_moe ** 2) / children * 100
    if group != "all" and (children < RULES["census_group_min_children"] or margin > RULES["census_poverty_max_margin_points"]):
        return cell(why="too_few")
    return cell(share * 100, n=int(children), moe=round(margin, 1))


# --------------------------------------------------------------------------
# State Education Department
# --------------------------------------------------------------------------
def school_tables() -> dict:
    ela = read("nysed_grade3_english.csv")
    ela = ela[ela.YEAR == "2026"]
    grad = read("nysed_graduation.csv")
    susp = read("nysed_suspensions.csv")
    spend = read("nysed_spending_per_student.csv")
    spend = spend[spend.YEAR == "2025"]
    enroll = read("nysed_enrollment.csv")
    ap = read("nysed_ap_exams.csv")
    return {"ela": ela, "grad": grad, "susp": susp, "spend": spend, "enroll": enroll, "ap": ap}


def grade3(t: dict, code: str, group: str) -> dict:
    rows = t["ela"][(t["ela"].ENTITY_CD == code) & (t["ela"].GROUP == group)]
    if rows.empty:
        return cell(why="too_few")
    tested, passed = number(rows.iloc[0].NUM_TESTED), number(rows.iloc[0].NUM_PROF)
    floor = RULES["school_group_min_students"] if group != "all" else 1
    if tested is None or passed is None or tested < floor:
        return cell(why="too_few")
    return cell(passed / tested * 100, n=int(tested))


def graduation(t: dict, code: str, group: str) -> dict:
    rows = t["grad"][(t["grad"].AGGREGATION_CODE == code) & (t["grad"].GROUP == group)]
    if rows.empty:
        return cell(why="no_high_school" if group == "all" else "too_few")
    cohort, grads = number(rows.iloc[0].ENROLL_CNT), number(rows.iloc[0].GRAD_CNT)
    floor = RULES["school_group_min_students"] if group != "all" else 1
    if cohort is None or grads is None or cohort < floor:
        return cell(why="too_few")
    return cell(grads / cohort * 100, n=int(cohort))


def suspensions(t: dict, code: str) -> dict:
    rows = t["susp"][t["susp"].ENTITY_CD == code].set_index("YEAR")
    students = t["enroll"][(t["enroll"].ENTITY_CD == code) & (t["enroll"].YEAR == "2025")]
    if "2025" not in rows.index or rows.loc["2025"].DATA_REPORTED != "Y":
        return cell(why="not_reported")
    count, before = number(rows.loc["2025"].NUM_SUSPENSIONS), number(rows.loc["2024"].NUM_SUSPENSIONS) if "2024" in rows.index else None
    if count == 0 and before is not None and before >= RULES["suspension_zero_is_missing_if_previous_year_at_least"]:
        return cell(why="not_reported")
    if students.empty or not number(students.iloc[0].K12):
        return cell(number(rows.loc["2025"].PER_SUSPENSIONS), n=int(count))       # fall back to the state's rounded percent
    return cell(count / number(students.iloc[0].K12) * 100, n=int(count))


def spending(t: dict, code: str) -> dict:
    rows = t["spend"][t["spend"].ENTITY_CD == code]
    value = number(rows.iloc[0].PER_FED_STATE_LOCAL_EXP) if not rows.empty else None
    return cell(value) if value else cell(why="not_reported")


def ap_score(t: dict, code: str, group: str) -> dict:
    rows = t["ap"][(t["ap"].AGGREGATION_CODE == code) & (t["ap"].GROUP == group)]
    if rows.empty:
        if group != "all":
            return cell(why="too_few")
        has_high_school = not t["grad"][t["grad"].AGGREGATION_CODE == code].empty
        return cell(why="not_reported" if has_high_school else "no_high_school")
    levels = [pd.to_numeric(rows[f"LEVEL{k}_CNT"], errors="coerce").fillna(0) for k in range(1, 6)]   # hidden counts become 0
    scored = sum(col.sum() for col in levels)                       # exams whose scores the state did not hide
    taken = pd.to_numeric(rows.TESTED_STUDENT_CNT, errors="coerce").fillna(0).sum()
    if scored < RULES["ap_min_scored_exams"]:
        return cell(why="too_few")
    points = sum(k * col.sum() for k, col in enumerate(levels, start=1))
    return cell(points / scored, n=int(taken), scored=int(scored))


# --------------------------------------------------------------------------
# Domestic violence: from police areas to school districts
# --------------------------------------------------------------------------
def domestic_violence(districts: pd.DataFrame) -> tuple[dict[str, dict], dict]:
    blocks = read("census_2020_population_by_police_area_and_district.csv")
    blocks["pop"] = blocks.population_2020.astype(int)
    victims = read("dcjs_domestic_violence_by_agency.csv")
    victims = victims[victims.year == "2025"].set_index("agency").victims.astype(int)
    areas = pd.read_csv(ROOT / "pipeline" / "police_areas.csv", dtype=str).fillna("")

    # which department polices each (town, village) piece of the county
    def department(row) -> str:
        if row.county_fips != "119":
            return ""                                               # the Putnam County part of a district
        if row.place_fips:
            match = areas[(areas.covers.isin(["village", "city"])) & (areas.fips == row.place_fips)]
        else:
            match = areas[(areas.covers == "town_outside_villages") & (areas.fips == row.town_fips)]
        return match.iloc[0].agency if not match.empty else ""

    blocks["agency"] = blocks.apply(department, axis=1)
    blocks["has_data"] = blocks.agency.isin(victims.index)
    area_pop = blocks[blocks.has_data].groupby("agency")["pop"].sum()
    blocks["victims"] = blocks.apply(                               # spread each department's victims by where its residents live
        lambda r: victims[r.agency] * r["pop"] / area_pop[r.agency] if r.has_data else 0.0, axis=1)

    out = {}
    for d in districts.itertuples():
        mine = blocks[blocks.census_district_id == d.census_geo_id]
        people, covered = mine["pop"].sum(), mine[mine.has_data]["pop"].sum()
        coverage = covered / people if people else 0
        if coverage < RULES["domestic_violence_min_coverage"]:
            out[d.nysed_code] = cell(why="low_coverage", coverage=round(coverage, 2))
        else:
            out[d.nysed_code] = cell(mine.victims.sum() / covered * 10000, coverage=round(coverage, 2),
                                     departments=sorted(mine[mine.has_data].agency.unique().tolist()))
    county_people = blocks[blocks.county_fips == "119"]["pop"].sum()
    county = cell(read("dcjs_domestic_violence_by_agency.csv").query("year == '2025' and agency == 'County Total'").victims.astype(int).iloc[0]
                  / county_people * 10000)
    return out, county


def communities(districts: pd.DataFrame) -> dict[str, list]:
    """Where each district's residents live, for the look-up panel."""
    blocks = read("census_2020_population_by_police_area_and_district.csv")
    blocks["pop"] = blocks.population_2020.astype(int)

    def place_name(r) -> str:
        if r.county_fips != "119":
            return "Putnam County"
        if r.village_or_city:
            return r.village_or_city.rsplit(" ", 1)[0]              # "Ardsley village" -> "Ardsley"
        return "Town of " + r.town.rsplit(" ", 1)[0]

    blocks["community"] = blocks.apply(place_name, axis=1)
    out = {}
    for d in districts.itertuples():
        mine = blocks[blocks.census_district_id == d.census_geo_id].groupby("community")["pop"].sum().sort_values(ascending=False)
        out[d.nysed_code] = [[name, round(n / mine.sum() * 100)] for name, n in mine.items() if n / mine.sum() >= 0.05]
    return out


# --------------------------------------------------------------------------
# Links between a factor and an outcome
# --------------------------------------------------------------------------
def strength_word(r: float) -> str:
    a = abs(r)
    return "Very strong" if a >= 0.7 else "Strong" if a >= 0.5 else "Moderate" if a >= 0.3 else "Weak" if a >= 0.1 else "Negligible"


def link(x: list, y: list, names: list) -> dict | None:
    """Everything the page says about one factor and one outcome."""
    pairs = [(a, b, n) for a, b, n in zip(x, y, names) if a is not None and b is not None]
    n = len(pairs)
    if n < 8:
        return {"n": n}
    xs, ys = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
    if xs.std() == 0 or ys.std() == 0:
        return {"n": n}
    r, p = stats.pearsonr(xs, ys)
    rho, p_rho = stats.spearmanr(xs, ys)
    z, se = math.atanh(r), 1 / math.sqrt(n - 3)
    fit = stats.linregress(xs, ys)
    # Would the finding survive if any single district were left out?
    alone = []
    for i in range(n):
        keep = np.arange(n) != i
        r_i, p_i = stats.pearsonr(xs[keep], ys[keep])
        alone.append((r_i, p_i, pairs[i][2]))
    clear = p < RULES["significance_level"]
    holds = all((p_i < RULES["significance_level"]) == clear and (r_i > 0) == (r > 0) for r_i, p_i, _ in alone) if clear else None
    swing = max(alone, key=lambda t: abs(t[0] - r))
    return {
        "n": n, "r": round(float(r), 3), "p": sig(p, 6), "lo": round(math.tanh(z - 1.96 * se), 2), "hi": round(math.tanh(z + 1.96 * se), 2),
        "rho": round(float(rho), 3), "p_rho": sig(p_rho, 6), "slope": sig(fit.slope, 10), "intercept": sig(fit.intercept, 10),
        "clear": bool(clear), "strength": strength_word(r), "holds_without_any_one": holds,
        "most_influential": swing[2], "r_without_it": round(float(swing[0]), 3),
        "r_min_without_one": round(float(min(a[0] for a in alone)), 3), "r_max_without_one": round(float(max(a[0] for a in alone)), 3),
    }


def holm(p_values: list[float]) -> list[float]:
    """Holm's adjustment: the cost of having looked at many links at once."""
    order = np.argsort(p_values)
    adjusted, running = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p_values) - rank) * p_values[i])
        adjusted[i] = min(1.0, running)
    return adjusted


# --------------------------------------------------------------------------
# Words on the page that come from the numbers
# --------------------------------------------------------------------------
def fmt(value: float, unit: str) -> str:
    if unit == "dollars":
        return f"${value:,.0f}"
    if unit == "percent":
        return f"{value:.0f}%"
    if unit == "per10k":
        return f"{value:.0f} per 10,000"
    return f"{value:.2f}"


def write_insights(links: dict, districts: list[dict]) -> list[dict]:
    """Four short findings. Each sentence is assembled from the results, so it cannot drift from them."""
    NOUN = {o: OUTCOMES[o]["noun"] for o in OUTCOMES}

    def L(f, o):
        return links[f"{f}|{o}|all"]

    def listing(items: list[str]) -> str:
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    def pattern(f: str, outcomes: list[str]) -> str:
        """'higher graduation rates and lower suspension rates'"""
        return listing([("higher " if L(f, o)["r"] > 0 else "lower ") + NOUN[o] for o in outcomes])

    def size(f: str, outcomes: list[str]) -> str:
        sizes = sorted(abs(L(f, o)["r"]) for o in outcomes)
        return f"r = {sizes[0]:.2f}" if len(sizes) == 1 else f"r from {sizes[0]:.2f} to {sizes[-1]:.2f} in size"

    def strongest(f: str, outcomes: list[str]) -> str:
        return max(outcomes, key=lambda o: abs(L(f, o)["r"]))

    cards = []
    for f, subject, title_all, title_some in (
        ("income", "Districts with higher household income", "Income lines up with every school result", "Income lines up with most school results"),
        ("child_poverty", "Districts where more children live in poverty", "Child poverty runs the other way", "Child poverty runs the other way"),
    ):
        clear = [o for o in OUTCOMES if L(f, o)["clear"]]
        if clear:
            text = f"{subject} tend to have {pattern(f, clear)} ({size(f, clear)})."
            if len(clear) < 4:
                text += f" There is no clear link with {listing([NOUN[o] for o in OUTCOMES if o not in clear])}."
            cards.append({"title": title_all if len(clear) == 4 else title_some, "text": text, "factor": f, "outcome": strongest(f, clear)})
        else:
            cards.append({"title": f"{FACTORS[f]['short']} shows no clear pattern", "factor": f, "outcome": "grade3",
                          "text": f"{FACTORS[f]['short']} shows no clear link with any of the 4 school results."})

    # spending
    clear = [o for o in OUTCOMES if L("spending", o)["clear"]]
    values = sorted(d["m"]["spending"]["all"]["v"] for d in districts if d["m"]["spending"]["all"]["v"])
    if clear:
        cards.append({"title": "Spending per student and results", "factor": "spending", "outcome": strongest("spending", clear),
                      "text": f"Districts that spend more per student tend to have {pattern('spending', clear)} ({size('spending', clear)})."})
    else:
        cards.append({"title": "Spending per student does not track results", "factor": "spending", "outcome": "grade3",
                      "text": f"Districts spend from {fmt(values[0], 'dollars')} to {fmt(values[-1], 'dollars')} per student, "
                              "yet spending shows no clear link with any of the 4 school results."})

    # domestic violence
    f = "domestic_violence"
    solid = [o for o in OUTCOMES if L(f, o)["clear"] and L(f, o)["holds_without_any_one"]]
    shaky = [o for o in OUTCOMES if L(f, o)["clear"] and not L(f, o)["holds_without_any_one"]]
    missing = sum(1 for d in districts if d["m"][f]["all"]["v"] is None)
    if solid:
        text = f"Districts with more reported domestic violence tend to have {pattern(f, solid)} ({size(f, solid)})."
    elif shaky:
        text = (f"Reported domestic violence looks linked to {listing([NOUN[o] for o in shaky])}, but the link disappears "
                f"when one district ({L(f, shaky[0])['most_influential']}) is left out.")
    else:
        text = "Reported domestic violence shows no clear link with any of the 4 school results."
    text += f" Treat this one with care: police departments count differently, and {missing} districts have no usable estimate."
    cards.append({"title": "Domestic violence figures are the least reliable here", "text": text, "factor": f,
                  "outcome": strongest(f, solid or shaky or list(OUTCOMES))})
    return cards


# --------------------------------------------------------------------------
# Map outlines
# --------------------------------------------------------------------------
def map_paths(districts: pd.DataFrame, width: int = 520) -> dict:
    """Turn latitude and longitude into SVG paths. The county is small enough
    that scaling longitude by the cosine of its latitude is accurate to a pixel."""
    geo = json.loads((RAW / "map" / "school_districts.geojson").read_text())
    rings_by_name = {}
    for feature in geo["features"]:
        g = feature["geometry"]
        polygons = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings_by_name[feature["properties"]["map_name"]] = [ring for poly in polygons for ring in poly]
    points = [pt for rings in rings_by_name.values() for ring in rings for pt in ring]
    lons, lats = [p[0] for p in points], [p[1] for p in points]
    squeeze = math.cos(math.radians((min(lats) + max(lats)) / 2))
    scale = width / ((max(lons) - min(lons)) * squeeze)
    height = round((max(lats) - min(lats)) * scale)

    def xy(pt):
        return round((pt[0] - min(lons)) * squeeze * scale, 1), round((max(lats) - pt[1]) * scale, 1)

    code = dict(zip(districts.map_name, districts.nysed_code))
    paths, centers = {}, {}
    for name, rings in rings_by_name.items():
        d = "".join("M" + "L".join(f"{x},{y}" for x, y in map(xy, ring)) + "Z" for ring in rings)
        key = code.get(name, "other:" + name)
        paths[key] = d
        big = max(rings, key=len)
        xs, ys = zip(*map(xy, big))
        centers[key] = [round(sum(xs) / len(xs), 1), round(sum(ys) / len(ys), 1)]
    return {"width": width, "height": height, "paths": paths, "centers": centers}


# --------------------------------------------------------------------------
# Put it together
# --------------------------------------------------------------------------
def build() -> dict:
    districts = pd.read_csv(ROOT / "pipeline" / "districts.csv", dtype=str)
    census, t = load_census(), school_tables()
    dv, dv_county = domestic_violence(districts)
    lives_in = communities(districts)

    def measures(nysed: str, geo: dict, is_district: bool) -> dict:
        m = {
            "income": {g: census_income(geo, g) for g in GROUPS},
            "child_poverty": {g: census_child_poverty(geo, g) for g in GROUPS},
            "grade3": {g: grade3(t, nysed, g) for g in GROUPS},
            "graduation": {g: graduation(t, nysed, g) for g in GROUPS},
            "ap": {g: ap_score(t, nysed, g) for g in GROUPS},
            "suspensions": {"all": suspensions(t, nysed)},
            "spending": {"all": spending(t, nysed)},
        }
        if is_district:
            m["domestic_violence"] = {"all": dv[nysed]}
        return m

    rows = []
    for d in districts.itertuples():
        geo = census[d.census_geo_id]
        students = t["enroll"][(t["enroll"].ENTITY_CD == d.nysed_code) & (t["enroll"].YEAR == "2026")]
        rows.append({
            "id": d.nysed_code, "name": d.name, "full_name": d.census_name,
            "students": int(number(students.iloc[0].K12)) if not students.empty else None,
            "residents": int(geo["B01003_E001"]), "lives_in": lives_in[d.nysed_code],
            "m": measures(d.nysed_code, geo, True),
        })

    county = {"name": "Westchester County", "m": measures(COUNTY_NYSED, census[COUNTY_CENSUS], False)}
    county["m"]["domestic_violence"] = {"all": dv_county}
    # The state publishes no county total for these two, so add up every district in the county.
    def in_county(frame, year=None):
        keep = frame.ENTITY_CD.str.startswith("66")
        return frame[keep & (frame.YEAR == year)] if year else frame[keep]

    s25, e25 = in_county(t["susp"], "2025"), in_county(t["enroll"], "2025")
    county["m"]["suspensions"] = {"all": cell(s25.NUM_SUSPENSIONS.map(number).sum() / e25.K12.map(number).sum() * 100)}
    money = in_county(t["spend"])
    money = money[money.PER_FED_STATE_LOCAL_EXP.map(number).notna()]
    county["m"]["spending"] = {"all": cell(money.FED_STATE_LOCAL_EXP.map(number).sum() / money.PUPIL_COUNT_TOT.map(number).sum())}
    state = {"name": "New York State", "m": measures(STATE_NYSED, census[STATE_CENSUS], False)}

    # every factor x outcome x group
    links = {}
    for f, fm in FACTORS.items():
        for o, om in OUTCOMES.items():
            for g in GROUPS:
                fg, og = (g if fm["by_group"] else "all"), (g if om["by_group"] else "all")
                if g != "all" and not (fm["by_group"] or om["by_group"]):
                    continue                                        # neither side is reported by group
                x = [r["m"][f][fg]["v"] for r in rows]
                y = [r["m"][o][og]["v"] for r in rows]
                links[f"{f}|{o}|{g}"] = link(x, y, [r["name"] for r in rows])
    main = [k for k in links if k.endswith("|all") and "r" in links[k]]
    for k, adj in zip(main, holm([links[k]["p"] for k in main])):
        links[k]["p_adjusted_for_16_tests"] = sig(adj, 6)
    for k in links:
        links[k].setdefault("clear", False)

    return {
        "built": pd.Timestamp.now(tz="America/New_York").strftime("%B %-d, %Y"),
        "factors": FACTORS, "outcomes": OUTCOMES, "groups": {g: v["label"] for g, v in GROUPS.items()},
        "districts": rows, "county": county, "state": state, "links": links,
        "insights": write_insights(links, rows), "map": map_paths(districts), "rules": RULES,
    }


def save(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    # one row per district
    table = []
    for r in data["districts"] + [data["county"], data["state"]]:
        line = {"district": r["name"], "nysed_code": r.get("id", ""), "students_2025_26": r.get("students"), "residents": r.get("residents")}
        for m, groups in r["m"].items():
            for g, c in groups.items():
                line[f"{m}_{g}" if g != "all" else m] = c["v"]
                if c.get("why"):
                    line[f"{m}_{g}_missing_because" if g != "all" else f"{m}_missing_because"] = c["why"]
        table.append(line)
    pd.DataFrame(table).to_csv(OUT / "districts.csv", index=False)
    # every link
    flat = []
    for key, k in data["links"].items():
        f, o, g = key.split("|")
        flat.append({"factor": f, "outcome": o, "group": g, **k})
    pd.DataFrame(flat).to_csv(OUT / "correlations.csv", index=False)
    (OUT / "dashboard_data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    # the page
    template = (ROOT / "pipeline" / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    (DOCS / "index.html").write_text(template.replace("/*__DATA__*/null", payload), encoding="utf-8")


def write_what_changed(data: dict) -> None:
    """The page that explains the rebuild. Its 'now' numbers come from this build; its 'before' numbers from the archived original."""
    template = ROOT / "pipeline" / "what_changed_template.html"
    if not template.exists():
        return
    old_names = {"median_income": "income", "children_poverty": "child_poverty", "domestic_violence": "domestic_violence",
                 "per_student_spending": "spending", "suspension_rate": "suspensions", "grade3_performance": "grade3",
                 "graduation_rate": "graduation", "ap_exam_score": "ap"}
    old = pd.read_csv(ROOT / "archive/2026-01/analysis/analysis/data/dash_data/all_correlations.csv")
    old = {(old_names[r.factor], old_names[r.outcome]): (r.r, bool(r.significant)) for r in old.itertuples()}

    def show(r: float, clear: bool) -> str:
        text = f"{r:.2f}".replace("-", "\u2212")
        return text if clear else f"{text} <small>not clear</small>"

    rows, clear_then, clear_now = [], {}, {}
    for f in FACTORS:
        for o in OUTCOMES:
            now = data["links"][f"{f}|{o}|all"]
            then_r, then_clear = old[(f, o)]
            clear_then[f] = clear_then.get(f, 0) + then_clear
            clear_now[f] = clear_now.get(f, 0) + now["clear"]
            rows.append(f"<tr><td>{FACTORS[f]['short']} and {OUTCOMES[o]['noun']}</td>"
                        f"<td class=\"n\">{show(then_r, then_clear)}</td><td class=\"n\">{show(now['r'], now['clear'])}</td></tr>")
    note = " ".join(f"{FACTORS[f]['short']} had a clear link with {clear_then[f]} of 4 results then and {clear_now[f]} of 4 now." for f in FACTORS)
    mount_vernon = next(d for d in data["districts"] if d["name"] == "Mount Vernon")
    not_reported = [d["name"] for d in data["districts"] if d["m"]["ap"]["all"].get("why") == "not_reported"]
    page = template.read_text(encoding="utf-8")
    for key, value in {
        "comparison_rows": "\n".join(rows), "comparison_note": note,
        "mv_susp": f"{mount_vernon['m']['suspensions']['all']['n']:,}",
        "ap_exams": f"{data['county']['m']['ap']['all']['n']:,}",
        "ap_missing": " and ".join(not_reported) if not_reported else "none",
        "page_kb": str(round((DOCS / "index.html").stat().st_size / 1000, -1))[:-2],
    }.items():
        page = page.replace("{{" + key + "}}", value)
    (DOCS / "what-changed.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    result = build()
    if (ROOT / "pipeline" / "template.html").exists():
        save(result)
        write_what_changed(result)
        print(f"Built docs/index.html with {len(result['districts'])} districts and {len(result['links'])} links.")
    else:
        print("template.html is missing, so nothing was written.")
