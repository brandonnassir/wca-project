"""
Data Cleaning Script for Westchester County Education Analysis
Prepares data for geospatial mapping and statistical correlation analysis.
"""

import pandas as pd
import numpy as np
import os
import re

# Define paths
INPUT_DIR = 'data_add_location'
OUTPUT_DIR = 'data_final'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)


# =============================================================================
# UTILITY FUNCTIONS FOR DATA TYPE CONVERSION
# =============================================================================

def clean_percentage(value):
    """Convert percentage string (e.g., '93%') to float (0.93)"""
    if pd.isna(value) or value == 'N/A' or value == '':
        return np.nan
    if isinstance(value, (int, float)):
        return float(value) / 100 if value > 1 else float(value)
    value = str(value).strip().replace('%', '')
    try:
        return float(value) / 100
    except ValueError:
        return np.nan


def clean_currency(value):
    """Convert currency string (e.g., '$31,865.00') to float (31865.00)"""
    if pd.isna(value) or value == 'N/A' or value == '':
        return np.nan
    if isinstance(value, (int, float)):
        return float(value)
    value = str(value).strip().replace('$', '').replace(',', '')
    try:
        return float(value)
    except ValueError:
        return np.nan


def clean_numeric(value):
    """Convert string to numeric, handling N/A values"""
    if pd.isna(value) or value == 'N/A' or value == '':
        return np.nan
    try:
        return float(value)
    except (ValueError, TypeError):
        return np.nan


def parse_objectids(objectid_str):
    """
    Parse OBJECTID field which can contain multiple IDs (e.g., '1,22,25').
    Returns a list of integer OBJECTIDs.
    """
    if pd.isna(objectid_str) or objectid_str == 'N/A':
        return []
    
    objectid_str = str(objectid_str).strip()
    # Split by comma and clean each ID
    ids = []
    for id_part in objectid_str.split(','):
        id_part = id_part.strip()
        if id_part:
            try:
                ids.append(int(id_part))
            except ValueError:
                continue
    return ids


# =============================================================================
# LOAD AND CLEAN INDIVIDUAL DATASETS
# =============================================================================

def load_municipal_boundaries():
    """Load the municipal boundaries reference data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'Municipal_Boundaries.csv'))
    df['OBJECTID'] = df['OBJECTID'].astype(int)
    return df


def clean_graduation_rate():
    """Clean high school graduation rate data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'high_school_cohort_graduation_rate_by_race_ethnicity_2023.csv'))
    
    # Convert percentage columns
    pct_cols = ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'AVG']
    for col in pct_cols:
        df[col] = df[col].apply(clean_percentage)
    
    # Rename AVG column for clarity
    df = df.rename(columns={'AVG': 'graduation_rate_avg'})
    
    return df


def clean_per_student_spending():
    """Clean per-student spending data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'per-student_spending_2000-2022.csv'))
    
    # Convert currency column
    df['2022'] = df['2022'].apply(clean_currency)
    df = df.rename(columns={'2022': 'per_student_spending_2022'})
    
    return df


def clean_grade3_performance():
    """Clean grade 3 English performance data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'student_performance_on_grade_3_english_by_race_ethnicity_2023.csv'))
    
    # Convert percentage columns
    pct_cols = ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'AVG']
    for col in pct_cols:
        df[col] = df[col].apply(clean_percentage)
    
    # Rename AVG column for clarity
    df = df.rename(columns={'AVG': 'grade3_performance_avg'})
    
    return df


def clean_suspensions():
    """Clean student suspensions data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'student_suspensions_2015-2022.csv'))
    
    # Convert percentage column
    df['2022'] = df['2022'].apply(clean_percentage)
    df = df.rename(columns={'2022': 'suspension_rate_2022'})
    
    return df


def clean_children_poverty():
    """Clean children living in poverty data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'children_living_in_poverty_by_race_ethnicity_2018-22.csv'))
    
    # Convert percentage columns
    pct_cols = ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'AVG']
    for col in pct_cols:
        df[col] = df[col].apply(clean_percentage)
    
    # Rename AVG column for clarity
    df = df.rename(columns={'AVG': 'children_poverty_avg'})
    
    return df


def clean_median_income():
    """Clean median household income data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'median_household_income_by_race_ethnicity_2018-22.csv'))
    
    # Convert currency columns
    currency_cols = ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'AVG']
    for col in currency_cols:
        df[col] = df[col].apply(clean_currency)
    
    # Rename AVG column for clarity
    df = df.rename(columns={'AVG': 'median_income_avg'})
    
    return df


def clean_people_poverty():
    """Clean people living in poverty data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'people_living_in_poverty_by_race_ethnicity_2018-22.csv'))
    
    # Convert percentage columns
    pct_cols = ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'AVG']
    for col in pct_cols:
        df[col] = df[col].apply(clean_percentage)
    
    # Rename AVG column for clarity
    df = df.rename(columns={'AVG': 'people_poverty_avg'})
    
    return df


def clean_domestic_violence():
    """Clean domestic violence reports data"""
    df = pd.read_csv(os.path.join(INPUT_DIR, 'reported_victims_of_domestic_violence_2009-2022.csv'))
    
    # Convert numeric column
    df['2022'] = df['2022'].apply(clean_numeric)
    df = df.rename(columns={'2022': 'domestic_violence_2022'})
    
    return df


# =============================================================================
# EXPAND SCHOOL DISTRICT DATA TO INDIVIDUAL OBJECTIDS
# =============================================================================

def expand_school_district_data(df):
    """
    Expand rows where school districts serve multiple municipalities (multiple OBJECTIDs).
    Each row will be duplicated for each OBJECTID it serves.
    """
    expanded_rows = []
    
    for _, row in df.iterrows():
        objectids = parse_objectids(row['OBJECTID'])
        
        if not objectids:
            # Keep row with NaN OBJECTID for state/county level data
            new_row = row.to_dict()
            new_row['OBJECTID'] = np.nan
            expanded_rows.append(new_row)
        else:
            # Create a row for each OBJECTID
            for oid in objectids:
                new_row = row.to_dict()
                new_row['OBJECTID'] = oid
                expanded_rows.append(new_row)
    
    return pd.DataFrame(expanded_rows)


# =============================================================================
# AGGREGATE SCHOOL DISTRICT DATA TO MUNICIPALITY LEVEL
# =============================================================================

def aggregate_to_municipality(df, value_cols, boundaries_df):
    """
    Aggregate school district data to municipality level.
    Takes the mean of values for districts sharing the same OBJECTID.
    """
    # First expand the data
    expanded_df = expand_school_district_data(df)
    
    # Filter out state/county level rows
    expanded_df = expanded_df[expanded_df['OBJECTID'].notna()].copy()
    expanded_df['OBJECTID'] = expanded_df['OBJECTID'].astype(int)
    
    # Group by OBJECTID and calculate mean of value columns
    agg_dict = {col: 'mean' for col in value_cols if col in expanded_df.columns}
    grouped = expanded_df.groupby('OBJECTID').agg(agg_dict).reset_index()
    
    # Merge with boundaries to get municipality name
    result = grouped.merge(boundaries_df[['OBJECTID', 'NAME']], on='OBJECTID', how='left')
    result = result.rename(columns={'NAME': 'Municipality'})
    
    return result


# =============================================================================
# CREATE NAME MAPPING FOR JOINING MUNICIPALITY DATA
# =============================================================================

def create_municipality_name_mapping():
    """
    Create a mapping to standardize municipality names between datasets.
    This handles cases where names differ slightly between files.
    """
    return {
        'Ossining': 'Ossining Town',
        'Village of Ossining': 'Ossining Village',
        'Mamaroneck': 'Mamaroneck Town',
        'Village of Mamaroneck': 'Mamaroneck Village',
        'Rye': 'Rye City',
        'Briarcliff': 'Briarcliff Manor',
        'Pelham': 'Pelham',
        'Pelham Manor': 'Pelham Manor',
    }


def standardize_municipality_names(df, col_name='Municipality'):
    """Apply standardized naming to municipality column"""
    mapping = create_municipality_name_mapping()
    df[col_name] = df[col_name].replace(mapping)
    return df


# =============================================================================
# MAIN DATA PROCESSING
# =============================================================================

def main():
    print("=" * 60)
    print("WESTCHESTER COUNTY EDUCATION DATA CLEANING")
    print("=" * 60)
    
    # Load reference data
    print("\n[1] Loading municipal boundaries reference...")
    boundaries = load_municipal_boundaries()
    print(f"    Loaded {len(boundaries)} municipalities")
    
    # =========================================================================
    # CLEAN SCHOOL DISTRICT LEVEL DATA
    # =========================================================================
    print("\n[2] Cleaning school district level datasets...")
    
    # Graduation rate
    print("    - High school graduation rate...")
    graduation = clean_graduation_rate()
    graduation_expanded = expand_school_district_data(graduation)
    
    # Per-student spending
    print("    - Per-student spending...")
    spending = clean_per_student_spending()
    spending_expanded = expand_school_district_data(spending)
    
    # Grade 3 performance
    print("    - Grade 3 English performance...")
    grade3 = clean_grade3_performance()
    grade3_expanded = expand_school_district_data(grade3)
    
    # Suspensions
    print("    - Student suspensions...")
    suspensions = clean_suspensions()
    suspensions_expanded = expand_school_district_data(suspensions)
    
    # =========================================================================
    # CLEAN MUNICIPALITY LEVEL DATA
    # =========================================================================
    print("\n[3] Cleaning municipality level datasets...")
    
    # Children in poverty
    print("    - Children living in poverty...")
    children_poverty = clean_children_poverty()
    children_poverty = standardize_municipality_names(children_poverty)
    
    # Median income
    print("    - Median household income...")
    median_income = clean_median_income()
    median_income = standardize_municipality_names(median_income)
    
    # People in poverty
    print("    - People living in poverty...")
    people_poverty = clean_people_poverty()
    people_poverty = standardize_municipality_names(people_poverty)
    
    # Domestic violence
    print("    - Domestic violence reports...")
    domestic_violence = clean_domestic_violence()
    domestic_violence = standardize_municipality_names(domestic_violence)
    
    # =========================================================================
    # AGGREGATE SCHOOL DATA TO MUNICIPALITY LEVEL
    # =========================================================================
    print("\n[4] Aggregating school district data to municipality level...")
    
    # Aggregate graduation rates
    graduation_agg = aggregate_to_municipality(
        graduation,
        ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'graduation_rate_avg'],
        boundaries
    )
    graduation_agg = graduation_agg.rename(columns={
        'Asian': 'graduation_asian',
        'Black_or_African_American': 'graduation_black',
        'Hispanic_or_Latino': 'graduation_hispanic',
        'White': 'graduation_white'
    })
    
    # Aggregate spending
    spending_agg = aggregate_to_municipality(
        spending,
        ['per_student_spending_2022'],
        boundaries
    )
    
    # Aggregate grade 3 performance
    grade3_agg = aggregate_to_municipality(
        grade3,
        ['Asian', 'Black_or_African_American', 'Hispanic_or_Latino', 'White', 'grade3_performance_avg'],
        boundaries
    )
    grade3_agg = grade3_agg.rename(columns={
        'Asian': 'grade3_asian',
        'Black_or_African_American': 'grade3_black',
        'Hispanic_or_Latino': 'grade3_hispanic',
        'White': 'grade3_white'
    })
    
    # Aggregate suspensions
    suspensions_agg = aggregate_to_municipality(
        suspensions,
        ['suspension_rate_2022'],
        boundaries
    )
    
    # =========================================================================
    # CREATE MERGED DATASET FOR CORRELATION ANALYSIS
    # =========================================================================
    print("\n[5] Creating merged dataset for correlation analysis...")
    
    # Start with OBJECTID and Municipality from boundaries
    merged = boundaries[['OBJECTID', 'NAME']].copy()
    merged = merged.rename(columns={'NAME': 'Municipality'})
    
    # Merge school district aggregated data
    merged = merged.merge(graduation_agg[['OBJECTID', 'graduation_rate_avg', 'graduation_asian', 
                                           'graduation_black', 'graduation_hispanic', 'graduation_white']], 
                          on='OBJECTID', how='left')
    merged = merged.merge(spending_agg[['OBJECTID', 'per_student_spending_2022']], 
                          on='OBJECTID', how='left')
    merged = merged.merge(grade3_agg[['OBJECTID', 'grade3_performance_avg', 'grade3_asian',
                                       'grade3_black', 'grade3_hispanic', 'grade3_white']], 
                          on='OBJECTID', how='left')
    merged = merged.merge(suspensions_agg[['OBJECTID', 'suspension_rate_2022']], 
                          on='OBJECTID', how='left')
    
    # For municipality-level data, we need to join on Municipality name
    # First standardize names in municipality data to match boundaries
    
    # Prepare municipality datasets for merging
    children_poverty_cols = children_poverty[['Municipality', 'OBJECTID', 'children_poverty_avg',
                                               'Asian', 'Black_or_African_American', 
                                               'Hispanic_or_Latino', 'White']].copy()
    children_poverty_cols = children_poverty_cols.rename(columns={
        'Asian': 'children_poverty_asian',
        'Black_or_African_American': 'children_poverty_black',
        'Hispanic_or_Latino': 'children_poverty_hispanic',
        'White': 'children_poverty_white'
    })
    # Use OBJECTID for joining
    children_poverty_cols['OBJECTID'] = children_poverty_cols['OBJECTID'].apply(clean_numeric)
    children_poverty_cols = children_poverty_cols.dropna(subset=['OBJECTID'])
    children_poverty_cols['OBJECTID'] = children_poverty_cols['OBJECTID'].astype(int)
    
    merged = merged.merge(children_poverty_cols.drop(columns=['Municipality']), 
                          on='OBJECTID', how='left')
    
    # Median income
    median_income_cols = median_income[['Municipality', 'OBJECTID', 'median_income_avg',
                                         'Asian', 'Black_or_African_American',
                                         'Hispanic_or_Latino', 'White']].copy()
    median_income_cols = median_income_cols.rename(columns={
        'Asian': 'median_income_asian',
        'Black_or_African_American': 'median_income_black',
        'Hispanic_or_Latino': 'median_income_hispanic',
        'White': 'median_income_white'
    })
    median_income_cols['OBJECTID'] = median_income_cols['OBJECTID'].apply(clean_numeric)
    median_income_cols = median_income_cols.dropna(subset=['OBJECTID'])
    median_income_cols['OBJECTID'] = median_income_cols['OBJECTID'].astype(int)
    
    merged = merged.merge(median_income_cols.drop(columns=['Municipality']), 
                          on='OBJECTID', how='left')
    
    # People in poverty
    people_poverty_cols = people_poverty[['Municipality', 'OBJECTID', 'people_poverty_avg',
                                           'Asian', 'Black_or_African_American',
                                           'Hispanic_or_Latino', 'White']].copy()
    people_poverty_cols = people_poverty_cols.rename(columns={
        'Asian': 'people_poverty_asian',
        'Black_or_African_American': 'people_poverty_black',
        'Hispanic_or_Latino': 'people_poverty_hispanic',
        'White': 'people_poverty_white'
    })
    people_poverty_cols['OBJECTID'] = people_poverty_cols['OBJECTID'].apply(clean_numeric)
    people_poverty_cols = people_poverty_cols.dropna(subset=['OBJECTID'])
    people_poverty_cols['OBJECTID'] = people_poverty_cols['OBJECTID'].astype(int)
    
    merged = merged.merge(people_poverty_cols.drop(columns=['Municipality']), 
                          on='OBJECTID', how='left')
    
    # Domestic violence
    domestic_violence_cols = domestic_violence[['Municipality', 'OBJECTID', 'domestic_violence_2022']].copy()
    domestic_violence_cols['OBJECTID'] = domestic_violence_cols['OBJECTID'].apply(clean_numeric)
    domestic_violence_cols = domestic_violence_cols.dropna(subset=['OBJECTID'])
    domestic_violence_cols['OBJECTID'] = domestic_violence_cols['OBJECTID'].astype(int)
    
    merged = merged.merge(domestic_violence_cols.drop(columns=['Municipality']), 
                          on='OBJECTID', how='left')
    
    # =========================================================================
    # SAVE CLEANED DATA
    # =========================================================================
    print("\n[6] Saving cleaned data to output directory...")
    
    # Individual cleaned datasets - school district level (with expanded OBJECTIDs)
    graduation_expanded.to_csv(os.path.join(OUTPUT_DIR, 'graduation_rate_cleaned.csv'), index=False)
    print(f"    - Saved graduation_rate_cleaned.csv")
    
    spending_expanded.to_csv(os.path.join(OUTPUT_DIR, 'per_student_spending_cleaned.csv'), index=False)
    print(f"    - Saved per_student_spending_cleaned.csv")
    
    grade3_expanded.to_csv(os.path.join(OUTPUT_DIR, 'grade3_performance_cleaned.csv'), index=False)
    print(f"    - Saved grade3_performance_cleaned.csv")
    
    suspensions_expanded.to_csv(os.path.join(OUTPUT_DIR, 'suspensions_cleaned.csv'), index=False)
    print(f"    - Saved suspensions_cleaned.csv")
    
    # Individual cleaned datasets - municipality level
    children_poverty.to_csv(os.path.join(OUTPUT_DIR, 'children_poverty_cleaned.csv'), index=False)
    print(f"    - Saved children_poverty_cleaned.csv")
    
    median_income.to_csv(os.path.join(OUTPUT_DIR, 'median_income_cleaned.csv'), index=False)
    print(f"    - Saved median_income_cleaned.csv")
    
    people_poverty.to_csv(os.path.join(OUTPUT_DIR, 'people_poverty_cleaned.csv'), index=False)
    print(f"    - Saved people_poverty_cleaned.csv")
    
    domestic_violence.to_csv(os.path.join(OUTPUT_DIR, 'domestic_violence_cleaned.csv'), index=False)
    print(f"    - Saved domestic_violence_cleaned.csv")
    
    # Aggregated school district data at municipality level
    graduation_agg.to_csv(os.path.join(OUTPUT_DIR, 'graduation_rate_by_municipality.csv'), index=False)
    print(f"    - Saved graduation_rate_by_municipality.csv")
    
    spending_agg.to_csv(os.path.join(OUTPUT_DIR, 'per_student_spending_by_municipality.csv'), index=False)
    print(f"    - Saved per_student_spending_by_municipality.csv")
    
    grade3_agg.to_csv(os.path.join(OUTPUT_DIR, 'grade3_performance_by_municipality.csv'), index=False)
    print(f"    - Saved grade3_performance_by_municipality.csv")
    
    suspensions_agg.to_csv(os.path.join(OUTPUT_DIR, 'suspensions_by_municipality.csv'), index=False)
    print(f"    - Saved suspensions_by_municipality.csv")
    
    # Master merged dataset for correlation analysis
    merged.to_csv(os.path.join(OUTPUT_DIR, 'master_dataset.csv'), index=False)
    print(f"    - Saved master_dataset.csv")
    
    # =========================================================================
    # CREATE GIS-READY DATASETS
    # =========================================================================
    print("\n[7] Creating GIS-ready datasets with OBJECTID for geojson mapping...")
    
    # Create education outcomes dataset (by municipality)
    education_outcomes = merged[['OBJECTID', 'Municipality', 
                                  'graduation_rate_avg', 'graduation_asian', 'graduation_black',
                                  'graduation_hispanic', 'graduation_white',
                                  'grade3_performance_avg', 'grade3_asian', 'grade3_black',
                                  'grade3_hispanic', 'grade3_white',
                                  'suspension_rate_2022']].copy()
    education_outcomes.to_csv(os.path.join(OUTPUT_DIR, 'gis_education_outcomes.csv'), index=False)
    print(f"    - Saved gis_education_outcomes.csv")
    
    # Create socioeconomic factors dataset (by municipality)
    socioeconomic = merged[['OBJECTID', 'Municipality',
                            'per_student_spending_2022',
                            'median_income_avg', 'median_income_asian', 'median_income_black',
                            'median_income_hispanic', 'median_income_white',
                            'children_poverty_avg', 'children_poverty_asian', 'children_poverty_black',
                            'children_poverty_hispanic', 'children_poverty_white',
                            'people_poverty_avg', 'people_poverty_asian', 'people_poverty_black',
                            'people_poverty_hispanic', 'people_poverty_white',
                            'domestic_violence_2022']].copy()
    socioeconomic.to_csv(os.path.join(OUTPUT_DIR, 'gis_socioeconomic_factors.csv'), index=False)
    print(f"    - Saved gis_socioeconomic_factors.csv")
    
    # =========================================================================
    # CREATE CORRELATION-READY DATASET
    # =========================================================================
    print("\n[8] Creating correlation-ready dataset...")
    
    # Select only numeric columns needed for correlation analysis
    correlation_cols = [
        'OBJECTID', 'Municipality',
        # Education outcomes (dependent variables)
        'suspension_rate_2022',
        'grade3_performance_avg',
        'graduation_rate_avg',
        # Socioeconomic factors (independent variables)
        'median_income_avg',
        'domestic_violence_2022',
        'people_poverty_avg',
        'children_poverty_avg',
        'per_student_spending_2022'
    ]
    
    correlation_data = merged[correlation_cols].copy()
    correlation_data.to_csv(os.path.join(OUTPUT_DIR, 'correlation_analysis_data.csv'), index=False)
    print(f"    - Saved correlation_analysis_data.csv")
    
    # =========================================================================
    # SUMMARY STATISTICS
    # =========================================================================
    print("\n" + "=" * 60)
    print("DATA CLEANING SUMMARY")
    print("=" * 60)
    print(f"\nTotal municipalities in master dataset: {len(merged)}")
    print(f"Municipalities with complete data: {len(merged.dropna())}")
    
    print("\nColumn statistics for correlation variables:")
    numeric_cols = ['suspension_rate_2022', 'grade3_performance_avg', 'graduation_rate_avg',
                    'median_income_avg', 'domestic_violence_2022', 'people_poverty_avg',
                    'children_poverty_avg', 'per_student_spending_2022']
    
    for col in numeric_cols:
        valid_count = merged[col].notna().sum()
        print(f"  - {col}: {valid_count} valid values")
    
    print("\n" + "=" * 60)
    print("OUTPUT FILES")
    print("=" * 60)
    print(f"\nAll cleaned data saved to: {OUTPUT_DIR}/")
    print("""
Files created:
├── Individual Cleaned Data (with expanded OBJECTIDs)
│   ├── graduation_rate_cleaned.csv
│   ├── per_student_spending_cleaned.csv
│   ├── grade3_performance_cleaned.csv
│   ├── suspensions_cleaned.csv
│   ├── children_poverty_cleaned.csv
│   ├── median_income_cleaned.csv
│   ├── people_poverty_cleaned.csv
│   └── domestic_violence_cleaned.csv
│
├── Aggregated by Municipality (for GIS mapping)
│   ├── graduation_rate_by_municipality.csv
│   ├── per_student_spending_by_municipality.csv
│   ├── grade3_performance_by_municipality.csv
│   └── suspensions_by_municipality.csv
│
├── GIS-Ready Datasets
│   ├── gis_education_outcomes.csv
│   └── gis_socioeconomic_factors.csv
│
├── Analysis-Ready Datasets
│   ├── master_dataset.csv (all variables merged)
│   └── correlation_analysis_data.csv (key variables for correlation)
""")
    
    print("Data cleaning complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
