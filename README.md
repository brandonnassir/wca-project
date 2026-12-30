# Income and schools in Westchester

An interactive dashboard that sets four facts about each of Westchester County's 40 school districts (household income, child poverty, reported domestic violence, spending per student) beside four school results (grade 3 English, graduation, suspensions, AP exam scores).

The map and the chart are linked: point at a district on one and it lights up on the other. Click to pin a district, or to leave it out and watch the link recalculate. A guided tour walks through the main findings.

- **Dashboard:** https://brandonnassir.github.io/income-and-schools/
- **What changed in the rebuild, and why:** https://brandonnassir.github.io/income-and-schools/what-changed.html
- **Its page on the portfolio:** https://brandonnassir.github.io/projects/income-and-schools.html

The first version was a Python (Dash) app on a rented server, built in January 2026. It was rebuilt in December 2026 as a single web page with newer data, school districts in place of towns, and corrected figures. The original code is in `archive/2026-01` and on the branch `saved-2026-12-21`, which stops at the last commit of the original. `archive/2026-01/saved-copy` holds a working copy of the original dashboard as plain files: download the folder and open its `index.html`. It is not part of the live site.

## Where things are

| Folder | What it holds |
| --- | --- |
| `docs/` | The finished site: plain files that need no server. `index.html` is the dashboard and `what-changed.html` the write-up. `fonts/rubik.woff2` is the Rubik typeface (SIL Open Font License). The live copy is this folder, copied into the `income-and-schools` folder of the portfolio repo (`brandonnassir/brandonnassir.github.io`). |
| `pipeline/` | The scripts and templates that build the site. |
| `data/raw/` | Small extracts of the public source files, Westchester rows only. `data/raw/README.md` says where each came from. |
| `data/processed/` | What the build produces: one row per district, every link, and the data the page reads. |
| `tests/` | Checks that recompute the numbers a second way from `data/raw`. |
| `archive/2026-01/` | The January 2026 project, unchanged, with its own README. |

## Rebuild the dashboard

Nothing needs downloading. The extracts in `data/raw` are enough.

```
pip install pandas numpy scipy pytest
python pipeline/build.py
python -m pytest tests
```

`build.py` writes `docs/index.html`, `docs/what-changed.html` and the files in `data/processed`. The page is one file with its data inside it, so it opens straight from disk.

The page works out each link again in the browser when a district is left out. One test runs that JavaScript with Node.js and compares it with scipy. Without Node.js installed, that test is skipped.

To change how the page looks or reads, edit `pipeline/template.html` and run `build.py` again. Do not edit `docs/index.html` by hand: the next build replaces it.

To put a new build online, copy everything in `docs/` over the `income-and-schools` folder in the portfolio repo and push that repo.

## Update the data for a new year

1. Change the addresses and year filters at the top of `pipeline/extract_sources.py` to the new files. The state lists them at https://data.nysed.gov/downloads.php.
2. Download the new domestic violence workbook by hand into `data/raw/dcjs/` (steps in `data/raw/README.md`).
3. Install [mdbtools](https://github.com/mdbtools/mdbtools) (`brew install mdbtools`), then run `python pipeline/extract_sources.py --download`. It fetches about 2 GB into `downloads/`, which is not saved to GitHub.
4. Update the years in the `FACTORS` and `OUTCOMES` blocks of `pipeline/build.py`, run `build.py`, then run the tests.

## The rules that decide what is shown

They are all in the `RULES` block at the top of `pipeline/build.py`, each with its reason. In short:

- A figure for one racial or ethnic group is left out where the group is too small in that district to measure reliably.
- A district that reports zero suspensions right after reporting 20 or more is treated as not reported.
- A district gets a domestic violence estimate only when police departments that publish their own numbers cover at least 75% of its residents.
- A link is called clear when a pattern that tight would turn up by chance less than 1 time in 20. Each clear link is also re-tested with every district left out in turn.

`pipeline/districts.csv` matches each district's state code to its Census code. `pipeline/police_areas.csv` says which town, village or city each police department covers.

## What it cannot tell you

- A link between two things does not show that one causes the other. Income, child poverty and reported violence overlap heavily.
- There are only 40 districts, and each counts the same whatever its size.
- Census figures come from a survey and carry a margin of error, which is large in small districts. Medians above $250,000 are reported as $250,001.
- AP scores cover only students who took an exam. Two districts have no AP results in the state's 2024-25 file.
- Domestic violence figures depend on what each police department reports, which varies a lot from one department and year to the next.
