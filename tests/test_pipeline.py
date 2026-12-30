"""
Checks that the dashboard's numbers still match their sources.

    python -m pytest tests

Each test recomputes something a second, independent way, straight from the
files in data/raw, and compares it with what build.py produced.
"""
import csv
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import build  # noqa: E402

RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="module")
def data():
    return build.build()


def district(data, name):
    return next(d for d in data["districts"] if d["name"] == name)


def raw_rows(name):
    with open(RAW / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_forty_districts_each_once(data):
    names = [d["name"] for d in data["districts"]]
    assert len(names) == 40 and len(set(names)) == 40


def test_every_district_is_on_the_map(data):
    assert all(d["id"] in data["map"]["paths"] for d in data["districts"])


def test_grade3_matches_the_state_file(data):
    row = next(r for r in raw_rows("nysed_grade3_english.csv")
               if r["ENTITY_NAME"] == "ARDSLEY UFSD" and r["YEAR"] == "2026" and r["GROUP"] == "all")
    expected = int(row["NUM_PROF"]) / int(row["NUM_TESTED"]) * 100
    assert district(data, "Ardsley")["m"]["grade3"]["all"]["v"] == pytest.approx(expected, abs=1e-3)
    assert abs(expected - float(row["PER_PROF"])) <= 0.5          # and agrees with the state's own rounded percent


def test_county_graduation_matches_the_state_file(data):
    row = next(r for r in raw_rows("nysed_graduation.csv") if r["AGGREGATION_NAME"] == "WESTCHESTER County" and r["GROUP"] == "all")
    assert data["county"]["m"]["graduation"]["all"]["v"] == pytest.approx(int(row["GRAD_CNT"]) / int(row["ENROLL_CNT"]) * 100, abs=1e-3)


def test_income_matches_the_census_file(data):
    cells = {(r["name"], r["cell"]): r["value"] for r in raw_rows("census_acs_2020_2024.csv")}
    assert district(data, "Mount Vernon")["m"]["income"]["all"]["v"] == float(cells[("Mount Vernon", "B19013_E001")])
    assert data["county"]["m"]["income"]["all"]["v"] == float(cells[("Westchester County", "B19013_E001")])


def test_top_coded_income_is_flagged(data):
    for d in data["districts"]:
        c = d["m"]["income"]["all"]
        assert (c["v"] == build.TOP_CODE) == bool(c.get("topcoded"))


def test_mount_vernon_suspensions_are_not_zero(data):
    """The original dashboard showed 0% here, from a year the district did not report."""
    c = district(data, "Mount Vernon")["m"]["suspensions"]["all"]
    assert c["v"] > 3 and c["n"] > 100


def test_a_zero_after_many_suspensions_counts_as_missing():
    tables = build.school_tables()
    s = tables["susp"].copy()
    mount_vernon = "660900010000"
    s.loc[(s.ENTITY_CD == mount_vernon) & (s.YEAR == "2025"), "NUM_SUSPENSIONS"] = "0"
    tables["susp"] = s
    assert build.suspensions(tables, mount_vernon) == {"v": None, "why": "not_reported"}


def test_ap_counts_each_exam_once(data):
    """The original added every student group together and reported ten times too many exams."""
    rows = [r for r in raw_rows("nysed_ap_exams.csv")
            if r["AGGREGATION_NAME"] == "ARDSLEY UFSD" and r["GROUP"] == "all" and r["AGGREGATION_TYPE"] == "District"]
    taken = sum(int(r["TESTED_STUDENT_CNT"]) for r in rows)
    c = district(data, "Ardsley")["m"]["ap"]["all"]
    assert c["n"] == taken and c["scored"] <= taken
    assert 1 <= c["v"] <= 5


def test_small_groups_are_left_out(data):
    r = build.RULES
    for d in data["districts"]:
        for g in ("asian", "black", "hispanic", "white"):
            for measure in ("grade3", "graduation"):
                c = d["m"][measure][g]
                assert c["v"] is None or c["n"] >= r["school_group_min_students"]
            c = d["m"]["child_poverty"][g]
            assert c["v"] is None or (c["n"] >= r["census_group_min_children"] and c["moe"] <= r["census_poverty_max_margin_points"])


def test_domestic_violence_needs_enough_coverage(data):
    for d in data["districts"]:
        c = d["m"]["domestic_violence"]["all"]
        assert (c["v"] is not None) == (c["coverage"] >= build.RULES["domestic_violence_min_coverage"])


def test_domestic_violence_adds_back_up(data):
    """Spreading each department's victims over districts must not create or lose any."""
    victims = {r["agency"]: int(r["victims"]) for r in raw_rows("dcjs_domestic_violence_by_agency.csv") if r["year"] == "2025"}
    assert sum(v for a, v in victims.items() if a != "County Total") == victims["County Total"]


def test_links_match_an_independent_calculation(data):
    for key, link in data["links"].items():
        if "r" not in link:
            continue
        f, o, g = key.split("|")
        fg = g if build.FACTORS[f]["by_group"] else "all"
        og = g if build.OUTCOMES[o]["by_group"] else "all"
        pairs = [(d["m"][f][fg]["v"], d["m"][o][og]["v"]) for d in data["districts"]]
        pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
        x, y = np.array(pairs).T
        assert link["n"] == len(pairs)
        assert link["r"] == pytest.approx(np.corrcoef(x, y)[0, 1], abs=1e-3)


def test_findings_only_claim_clear_links(data):
    for card in data["insights"]:
        link = data["links"][f"{card['factor']}|{card['outcome']}|all"]
        if "no clear link" not in card["text"]:
            assert link["clear"]


def test_page_was_built_with_the_data():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "/*__DATA__*/" not in page
    payload = re.search(r"const DATA = (\{.*?\});\n</script>", page, re.S).group(1)
    assert len(json.loads(payload)["districts"]) == 40


def test_what_changed_page_has_no_blanks():
    page = (ROOT / "docs" / "what-changed.html").read_text(encoding="utf-8")
    assert "{{" not in page


def test_the_pages_own_statistics_agree_with_scipy(data):
    """The page recalculates a link when a district is left out. Its arithmetic, written in JavaScript, has to match scipy's."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs Node.js to run the page's own code")
    from scipy import stats
    page = (ROOT / "pipeline" / "template.html").read_text(encoding="utf-8")
    code = page[page.index("function lgamma(x)"):page.index("function usable(")]
    cases = []
    for key, link in data["links"].items():
        if "r" not in link:
            continue
        f, o, g = key.split("|")
        fg = g if build.FACTORS[f]["by_group"] else "all"
        og = g if build.OUTCOMES[o]["by_group"] else "all"
        pairs = [(d["m"][f][fg]["v"], d["m"][o][og]["v"]) for d in data["districts"]]
        pairs = [[x, y] for x, y in pairs if x is not None and y is not None]
        cases.append(pairs)
        cases.append(pairs[1:])              # and with one district left out
        cases.append(pairs[:-3])             # and with three
    script = (f"const ALPHA = {build.RULES['significance_level']};\n{code}\n"
              "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
              "console.log(JSON.stringify(cases.map(c => corr(c))));")
    answers = json.loads(subprocess.run([node, "-e", script], input=json.dumps(cases), capture_output=True, text=True, check=True).stdout)
    assert len(answers) == len(cases) > 100
    for pairs, got in zip(cases, answers):
        x, y = np.array(pairs).T
        r, p = stats.pearsonr(x, y)
        fit = stats.linregress(x, y)
        assert got["r"] == pytest.approx(r, abs=1e-9)
        assert got["p"] == pytest.approx(p, rel=1e-4, abs=1e-12)
        assert got["slope"] == pytest.approx(fit.slope, rel=1e-9)
        assert got["intercept"] == pytest.approx(fit.intercept, rel=1e-7, abs=1e-9)
        assert got["clear"] == (p < build.RULES["significance_level"])


def test_the_site_stands_alone():
    """Nothing on the live pages is fetched from another server, and nothing points at the old one."""
    for name in ("index.html", "what-changed.html"):
        page = (ROOT / "docs" / name).read_text(encoding="utf-8")
        loaded = re.findall(r'<(?:script|link|img|iframe|source)[^>]+(?:src|href)="(https?://[^"]+)"', page)
        assert loaded == [], f"{name} loads {loaded}"
        assert "elasticbeanstalk" not in page and "amazonaws" not in page
        for target in re.findall(r'(?:href|src)="([^"#:]+)"', page):          # every relative link has a file behind it
            assert (ROOT / "docs" / target).is_file(), f"{name} points to {target}, which is missing"


def test_the_original_is_kept_but_not_online():
    assert not (ROOT / "docs" / "original").exists()
    assert (ROOT / "archive" / "2026-01" / "saved-copy" / "index.html").is_file()
    assert (ROOT / "archive" / "2026-01" / "dash" / "application.py").is_file()
