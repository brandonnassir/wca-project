# Source files

Everything here is public. The files were downloaded on December 29, 2026 and cut down to the rows for Westchester by `pipeline/extract_sources.py`.

| File here | What it is | Year | Source file |
| --- | --- | --- | --- |
| `nysed_grade3_english.csv` | Grade 3 English results, by student group | Spring 2026 | NYSED Report Card Database, `SRC2026.zip`, table "Annual EM ELA" |
| `nysed_graduation.csv` | Four-year graduation, by student group | Class of 2025 (started grade 9 in 2021, counted through August 2025) | NYSED Graduation Rate Database 2024-25 |
| `nysed_suspensions.csv` | Students suspended at least one full day | 2020-21 to 2024-25 | NYSED Student and Educator Database, `STUDED2025.zip` and `STUDED2023.zip`, table "Suspensions" |
| `nysed_spending_per_student.csv` | Federal, state and local spending per student | 2023-24 and 2024-25 | NYSED Report Card Database, `SRC2025.zip`, table "Expenditures per Pupil" |
| `nysed_ap_exams.csv` | AP exams taken and scores, by exam, grade and student group | 2024-25 | NYSED AP and IB data, `APIB25.zip` |
| `nysed_enrollment.csv` | Students enrolled, kindergarten to grade 12 | 2023-24 to 2025-26 | NYSED Enrollment Database, `ENROLLMENT_2026.zip` |
| `census_acs_2020_2024.csv` | Median household income (table B19013), poverty by age (B17001), households (B11001) and population (B01003), overall and for four racial and ethnic groups | 2020-24 | U.S. Census Bureau, American Community Survey 5-year table-based summary file |
| `census_2020_population_by_police_area_and_district.csv` | People counted in each town, village or city, split by school district | 2020 | U.S. Census Bureau, 2020 Census redistricting file for New York (`ny2020.pl.zip`), added up from census blocks |
| `dcjs/westchester-DV20xx.xls(x)` | Domestic violence victims reported by each police agency | 2022 to 2025 | New York State Division of Criminal Justice Services |
| `dcjs_domestic_violence_by_agency.csv` | The same, read out of the workbooks | 2022 to 2025 | Made by `extract_sources.py` |
| `map/school_districts.geojson` | School district outlines, simplified | | Westchester County GIS, via `pipeline/make_map.py` |
| `map/original_towns.geojson` | Town outlines used by the archived original, simplified | | Westchester County GIS, via `pipeline/make_map.py` |

State education files: https://data.nysed.gov/downloads.php

Census files: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/

## Getting the domestic violence workbook

The state's site hands out this file from a search form, so a script cannot fetch it.

1. Open https://criminaljustice.ny.gov/domestic-violence-data
2. Under the definitions, choose the county **Westchester** and press **Submit**.
3. Download the newest year and save it in `data/raw/dcjs/` under its own name, such as `westchester-DV2026.xlsx`.
4. Run `python pipeline/extract_sources.py`.

## Things to know about these files

- **Census racial and ethnic groups** are White alone and not Hispanic, Black alone, Asian alone, and Hispanic or Latino of any race. The state's school groups are similar but not identical.
- **The state hides** school results for groups of fewer than 5 students. Those cells hold `s` or `-`.
- **Suspensions** for Mount Vernon in 2021-22 are 0 in the state's file, between 13 the year before and 415 the year after. The dashboard does not use that year.
- **AP data** lists each exam once for every student group it belongs to. Only the "All Students" rows give a true count. Yonkers and Briarcliff Manor have no AP rows for 2024-25.
- **State Police counts** of domestic violence changed method in 2024, the state says, and should not be compared with earlier years.
