"""
AP/IB Assessment Data Preparation Script

This script processes the AP_IB_Assessment_2024_Westchester.csv file and creates
three aggregated CSV files grouped by:
1. Municipality (LEA_NAME)
2. Municipality & Course (LEA_NAME + ITEM_DESC)
3. Municipality & Course & Grade (LEA_NAME + ITEM_DESC + GRADE_LEVEL)

For each grouping, it calculates the sum of level counts and the weighted average score.
"""

import pandas as pd
import numpy as np


def load_and_clean_data(filepath: str) -> pd.DataFrame:
    """Load the CSV and clean the level count columns."""
    df = pd.read_csv(filepath)
    
    # Define level count columns
    level_cols = ['level1_cnt', 'level2_cnt', 'level3_cnt', 'level4_cnt', 'level5_cnt']
    
    # Replace '-' and other non-numeric values with 0, then convert to numeric
    for col in level_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    
    # Filter out rows where LEA_NAME is empty (county-level aggregations)
    df = df[df['LEA_NAME'].notna() & (df['LEA_NAME'] != '')]
    
    return df


def calculate_weighted_average(group_df: pd.DataFrame) -> float:
    """
    Calculate weighted average score based on level counts.
    AP scores range from 1-5, so:
    avg = (1*level1 + 2*level2 + 3*level3 + 4*level4 + 5*level5) / total_students
    """
    total_l1 = group_df['level1_cnt'].sum()
    total_l2 = group_df['level2_cnt'].sum()
    total_l3 = group_df['level3_cnt'].sum()
    total_l4 = group_df['level4_cnt'].sum()
    total_l5 = group_df['level5_cnt'].sum()
    
    total_students = total_l1 + total_l2 + total_l3 + total_l4 + total_l5
    
    if total_students == 0:
        return np.nan
    
    weighted_sum = (1 * total_l1 + 2 * total_l2 + 3 * total_l3 + 
                   4 * total_l4 + 5 * total_l5)
    
    return round(weighted_sum / total_students, 3)


def aggregate_by_municipality(df: pd.DataFrame) -> pd.DataFrame:
    """Group by Municipality (LEA_NAME) and calculate totals and average."""
    level_cols = ['level1_cnt', 'level2_cnt', 'level3_cnt', 'level4_cnt', 'level5_cnt']
    
    # Group and sum level counts
    grouped = df.groupby('LEA_NAME')[level_cols].sum().reset_index()
    
    # Calculate average score for each municipality
    grouped['avg_score'] = grouped.apply(
        lambda row: calculate_weighted_average(pd.DataFrame([row])), axis=1
    )
    
    # Calculate total students
    grouped['total_students'] = grouped[level_cols].sum(axis=1)
    
    # Rename for clarity
    grouped = grouped.rename(columns={'LEA_NAME': 'municipality'})
    
    return grouped


def aggregate_by_municipality_course(df: pd.DataFrame) -> pd.DataFrame:
    """Group by Municipality & Course and calculate totals and average."""
    level_cols = ['level1_cnt', 'level2_cnt', 'level3_cnt', 'level4_cnt', 'level5_cnt']
    
    # Group and sum level counts
    grouped = df.groupby(['LEA_NAME', 'ITEM_DESC'])[level_cols].sum().reset_index()
    
    # Calculate average score for each group
    grouped['avg_score'] = grouped.apply(
        lambda row: calculate_weighted_average(pd.DataFrame([row])), axis=1
    )
    
    # Calculate total students
    grouped['total_students'] = grouped[level_cols].sum(axis=1)
    
    # Rename for clarity
    grouped = grouped.rename(columns={
        'LEA_NAME': 'municipality',
        'ITEM_DESC': 'course'
    })
    
    return grouped


def aggregate_by_municipality_course_grade(df: pd.DataFrame) -> pd.DataFrame:
    """Group by Municipality, Course & Grade and calculate totals and average."""
    level_cols = ['level1_cnt', 'level2_cnt', 'level3_cnt', 'level4_cnt', 'level5_cnt']
    
    # Group and sum level counts
    grouped = df.groupby(['LEA_NAME', 'ITEM_DESC', 'GRADE_LEVEL'])[level_cols].sum().reset_index()
    
    # Calculate average score for each group
    grouped['avg_score'] = grouped.apply(
        lambda row: calculate_weighted_average(pd.DataFrame([row])), axis=1
    )
    
    # Calculate total students
    grouped['total_students'] = grouped[level_cols].sum(axis=1)
    
    # Rename for clarity
    grouped = grouped.rename(columns={
        'LEA_NAME': 'municipality',
        'ITEM_DESC': 'course',
        'GRADE_LEVEL': 'grade'
    })
    
    return grouped


def main():
    # File paths
    input_file = 'AP_IB_Assessment_2024_Westchester.csv'
    output_municipality = 'avg_by_municipality.csv'
    output_municipality_course = 'avg_by_municipality_course.csv'
    output_municipality_grade = 'avg_by_municipality_course_grade.csv'
    
    print(f"Loading data from {input_file}...")
    df = load_and_clean_data(input_file)
    print(f"Loaded {len(df)} rows of data")
    print(f"Found {df['LEA_NAME'].nunique()} unique municipalities")
    print(f"Found {df['ITEM_DESC'].nunique()} unique courses")
    print(f"Found {df['GRADE_LEVEL'].nunique()} unique grade levels")
    
    # Generate the three aggregated datasets
    print("\n--- Aggregating by Municipality ---")
    df_municipality = aggregate_by_municipality(df)
    df_municipality.to_csv(output_municipality, index=False)
    print(f"Saved {len(df_municipality)} rows to {output_municipality}")
    print(df_municipality.head(10).to_string())
    
    print("\n--- Aggregating by Municipality & Course ---")
    df_municipality_course = aggregate_by_municipality_course(df)
    df_municipality_course.to_csv(output_municipality_course, index=False)
    print(f"Saved {len(df_municipality_course)} rows to {output_municipality_course}")
    print(df_municipality_course.head(10).to_string())
    
    print("\n--- Aggregating by Municipality, Course & Grade ---")
    df_municipality_grade = aggregate_by_municipality_course_grade(df)
    df_municipality_grade.to_csv(output_municipality_grade, index=False)
    print(f"Saved {len(df_municipality_grade)} rows to {output_municipality_grade}")
    print(df_municipality_grade.head(10).to_string())
    
    print("\n=== Processing Complete ===")
    print(f"Output files created:")
    print(f"  1. {output_municipality}")
    print(f"  2. {output_municipality_course}")
    print(f"  3. {output_municipality_grade}")


if __name__ == "__main__":
    main()
