"""
Regression Data Preparation for Dash Dashboard
Westchester County Education Outcomes Analysis

This script prepares and saves all data needed for the interactive Dash dashboard,
specifically for the four correlation plots:
1. Educational Outcomes vs Median Household Income
2. Educational Outcomes vs Children Living in Poverty
3. Educational Outcomes vs Domestic Violence Reports
4. Educational Outcomes vs Per Student Spending
"""

import pandas as pd
import numpy as np
from scipy import stats
from scipy.stats import pearsonr
import json
import os

# ============================================================================
# CONFIGURATION
# ============================================================================

# Input/Output paths
INPUT_DATA_PATH = 'data/master_dataset.csv'
OUTPUT_DIR = 'analysis/data/dash_data'

# Define the four socio-economic factors for analysis
SOCIO_ECONOMIC_FACTORS = {
    'median_income': {
        'column': 'median_income_avg',
        'label': 'Median Household Income ($)',
        'short_label': 'Median Income',
        'format': '${:,.0f}',
        'color': '#2E86AB'
    },
    'children_poverty': {
        'column': 'children_poverty_avg',
        'label': 'Children Living in Poverty (%)',
        'short_label': 'Children Poverty',
        'format': '{:.1%}',
        'color': '#C73E1D'
    },
    'domestic_violence': {
        'column': 'domestic_violence_2022',
        'label': 'Domestic Violence Reports',
        'short_label': 'Domestic Violence',
        'format': '{:.0f}',
        'color': '#A23B72'
    },
    'per_student_spending': {
        'column': 'per_student_spending_2022',
        'label': 'Per Student Spending ($)',
        'short_label': 'Per Student Spending',
        'format': '${:,.0f}',
        'color': '#3B1F2B'
    }
}

# Define educational outcomes
EDUCATION_OUTCOMES = {
    'suspension_rate': {
        'column': 'suspension_rate_2022',
        'label': 'Suspension Rate (2022)',
        'short_label': 'Suspension Rate',
        'format': '{:.1%}',
        'color': '#E63946'
    },
    'grade3_performance': {
        'column': 'grade3_performance_avg',
        'label': 'Grade 3 Performance',
        'short_label': 'Grade 3 Performance',
        'format': '{:.1%}',
        'color': '#457B9D'
    },
    'graduation_rate': {
        'column': 'graduation_rate_avg',
        'label': 'High School Graduation Rate',
        'short_label': 'Graduation Rate',
        'format': '{:.1%}',
        'color': '#2A9D8F'
    },
    'ap_exam_score': {
        'column': 'avg_score',
        'label': 'Average AP Exam Score',
        'short_label': 'AP Exam Score',
        'format': '{:.2f}',
        'color': '#F4A261'
    }
}


def load_data(filepath):
    """Load the master dataset."""
    df = pd.read_csv(filepath)
    print(f"Loaded {len(df)} municipalities from {filepath}")
    return df


def calculate_regression_stats(x, y):
    """
    Calculate correlation and regression statistics for two variables.
    Returns None if insufficient data.
    """
    # x & y are numpy arrays
    # Create mask for valid (non-NaN) values
    # Only keep postionl elements that exist in both x & y (numpy arrarys)
    mask = ~(np.isnan(x) | np.isnan(y)) 
    x_clean = x[mask]
    y_clean = y[mask]
    
    n = len(x_clean) # How many data points are left after cleaning?
    
    if n < 3: # Remove analyis where their exist less than 3 data points
        return None
    
    # Pearson correlation
    pearson_r, pearson_p = pearsonr(x_clean, y_clean)
    
    # Linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(x_clean, y_clean)
    
    # Calculate regression line points for graphing purposes
    x_min, x_max = x_clean.min(), x_clean.max() 
    x_range = np.linspace(x_min, x_max, 100)
    y_pred = slope * x_range + intercept # Predicted y values for the regression line for graphing purposes
    
    return {
        'n': int(n), # How many data points are left after cleaning?
        'pearson_r': float(pearson_r),
        'pearson_p': float(pearson_p),
        'r_squared': float(r_value ** 2),
        'slope': float(slope),
        'intercept': float(intercept),
        'std_err': float(std_err),
        'is_significant': pearson_p < 0.05, # Is the correlation significant at the 0.05 level?
        'significance_level': '***' if pearson_p < 0.001 else '**' if pearson_p < 0.01 else '*' if pearson_p < 0.05 else '',
        'regression_line': {
            'x': x_range.tolist(),
            'y': y_pred.tolist()
        },
        'x_range': [float(x_min), float(x_max)],
        'y_range': [float(y_clean.min()), float(y_clean.max())]
    }


def prepare_scatter_data(df, x_col, y_col):
    """
    Prepare scatter plot data points with municipality labels.
    """
    # Get valid data points
    mask = ~(df[x_col].isna() | df[y_col].isna())
    valid_df = df[mask].copy()
    
    return {
        'x': valid_df[x_col].tolist(),
        'y': valid_df[y_col].tolist(),
        'municipalities': valid_df['Municipality'].tolist(),
        'n': len(valid_df)
    }


def prepare_factor_data(df, factor_key, factor_config):
    """
    Prepare all data for one socio-economic factor vs all education outcomes.
    """
    factor_col = factor_config['column']
    
    factor_data = {
        'key': factor_key,
        'label': factor_config['label'],
        'short_label': factor_config['short_label'],
        'format': factor_config['format'],
        'color': factor_config['color'],
        'outcomes': {}
    }
    
    for outcome_key, outcome_config in EDUCATION_OUTCOMES.items():
        outcome_col = outcome_config['column']
        
        # Get scatter data
        scatter_data = prepare_scatter_data(df, factor_col, outcome_col)
        
        # Get regression stats
        x_values = df[factor_col].values
        y_values = df[outcome_col].values
        regression_stats = calculate_regression_stats(x_values, y_values)
        
        factor_data['outcomes'][outcome_key] = {
            'key': outcome_key,
            'label': outcome_config['label'],
            'short_label': outcome_config['short_label'],
            'format': outcome_config['format'],
            'color': outcome_config['color'],
            'scatter': scatter_data,
            'regression': regression_stats
        }
    
    return factor_data


def prepare_summary_statistics(all_factor_data):
    """
    Prepare summary statistics for all correlations (for summary table/heatmap).
    """
    summary = {
        'factors': list(SOCIO_ECONOMIC_FACTORS.keys()),
        'outcomes': list(EDUCATION_OUTCOMES.keys()),
        'factor_labels': {k: v['label'] for k, v in SOCIO_ECONOMIC_FACTORS.items()},
        'outcome_labels': {k: v['label'] for k, v in EDUCATION_OUTCOMES.items()},
        'correlations': [],
        'matrix': {
            'r_values': [],
            'p_values': [],
            'significant': []
        }
    }
    
    for factor_key in SOCIO_ECONOMIC_FACTORS.keys():
        r_row = []
        p_row = []
        sig_row = []
        
        for outcome_key in EDUCATION_OUTCOMES.keys():
            factor_data = all_factor_data[factor_key]
            outcome_data = factor_data['outcomes'][outcome_key]
            regression = outcome_data['regression']
            
            if regression:
                r_val = regression['pearson_r']
                p_val = regression['pearson_p']
                is_sig = regression['is_significant']
                
                summary['correlations'].append({
                    'factor': factor_key,
                    'factor_label': SOCIO_ECONOMIC_FACTORS[factor_key]['label'],
                    'outcome': outcome_key,
                    'outcome_label': EDUCATION_OUTCOMES[outcome_key]['label'],
                    'r': r_val,
                    'p': p_val,
                    'r_squared': regression['r_squared'],
                    'n': regression['n'],
                    'significant': is_sig,
                    'significance_level': regression['significance_level']
                })
                
                r_row.append(r_val)
                p_row.append(p_val)
                sig_row.append(is_sig)
            else:
                r_row.append(None)
                p_row.append(None)
                sig_row.append(False)
        
        summary['matrix']['r_values'].append(r_row)
        summary['matrix']['p_values'].append(p_row)
        summary['matrix']['significant'].append(sig_row)
    
    return summary


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder for numpy types."""
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def save_json(data, filepath):
    """Save data to JSON file."""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2, cls=NumpyEncoder)
    print(f"Saved: {filepath}")


def save_csv_for_plots(all_factor_data, output_dir):
    """
    Save individual CSV files for each factor's scatter plots.
    Useful if you prefer CSV over JSON for some visualizations.
    """
    for factor_key, factor_data in all_factor_data.items():
        rows = []
        
        for outcome_key, outcome_data in factor_data['outcomes'].items():
            scatter = outcome_data['scatter']
            
            for i in range(scatter['n']):
                rows.append({
                    'municipality': scatter['municipalities'][i],
                    'factor_key': factor_key,
                    'factor_label': factor_data['label'],
                    'factor_value': scatter['x'][i],
                    'outcome_key': outcome_key,
                    'outcome_label': outcome_data['label'],
                    'outcome_value': scatter['y'][i]
                })
        
        df = pd.DataFrame(rows)
        filepath = os.path.join(output_dir, f'{factor_key}_scatter_data.csv')
        df.to_csv(filepath, index=False)
        print(f"Saved: {filepath}")


def main():
    """Main execution function."""
    
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load data
    print("=" * 60)
    print("Loading data...")
    print("=" * 60)
    df = load_data(INPUT_DATA_PATH)
    
    # Prepare data for each factor
    print("\n" + "=" * 60)
    print("Preparing regression data for each factor...")
    print("=" * 60)
    
    all_factor_data = {}
    
    for factor_key, factor_config in SOCIO_ECONOMIC_FACTORS.items():
        print(f"\nProcessing: {factor_config['label']}")
        factor_data = prepare_factor_data(df, factor_key, factor_config)
        all_factor_data[factor_key] = factor_data
        
        # Print correlation summary
        for outcome_key, outcome_data in factor_data['outcomes'].items():
            reg = outcome_data['regression']
            if reg:
                sig = reg['significance_level']
                print(f"  → {outcome_data['short_label']}: r={reg['pearson_r']:.3f}{sig}, n={reg['n']}")
            else:
                print(f"  → {outcome_data['short_label']}: Insufficient data")
    
    # Prepare summary statistics
    print("\n" + "=" * 60)
    print("Preparing summary statistics...")
    print("=" * 60)
    summary_stats = prepare_summary_statistics(all_factor_data)
    
    # Save all data
    print("\n" + "=" * 60)
    print("Saving data files...")
    print("=" * 60)
    
    # Save complete data as single JSON (all-in-one for Dash)
    complete_data = {
        'metadata': {
            'title': 'Westchester County Education Outcomes Analysis',
            'description': 'Correlations between socio-economic factors and educational outcomes',
            'factors': SOCIO_ECONOMIC_FACTORS,
            'outcomes': EDUCATION_OUTCOMES
        },
        'factor_data': all_factor_data,
        'summary': summary_stats
    }
    save_json(complete_data, os.path.join(OUTPUT_DIR, 'regression_complete.json'))
    
    # Save individual factor JSON files (for lazy loading if needed)
    for factor_key, factor_data in all_factor_data.items():
        save_json(factor_data, os.path.join(OUTPUT_DIR, f'{factor_key}_data.json'))
    
    # Save summary as separate file
    save_json(summary_stats, os.path.join(OUTPUT_DIR, 'summary_statistics.json'))
    
    # Save CSV files for each factor
    save_csv_for_plots(all_factor_data, OUTPUT_DIR)
    
    # Save a flat CSV with all correlations for easy reference
    correlations_df = pd.DataFrame(summary_stats['correlations'])
    correlations_df.to_csv(os.path.join(OUTPUT_DIR, 'all_correlations.csv'), index=False)
    print(f"Saved: {os.path.join(OUTPUT_DIR, 'all_correlations.csv')}")
    
    # Print final summary
    print("\n" + "=" * 60)
    print("DATA PREPARATION COMPLETE")
    print("=" * 60)
    print(f"\nOutput directory: {OUTPUT_DIR}")
    print("\nFiles generated:")
    print("  JSON Files:")
    print("    - regression_complete.json  (all data in one file)")
    print("    - summary_statistics.json   (correlation summary)")
    print("    - [factor]_data.json        (individual factor files)")
    print("  CSV Files:")
    print("    - all_correlations.csv      (correlation table)")
    print("    - [factor]_scatter_data.csv (scatter plot data)")
    
    print("\n" + "=" * 60)
    print("CORRELATION SUMMARY")
    print("=" * 60)
    print(f"\n{'Factor':<30} {'Outcome':<25} {'r':>8} {'p':>10} {'Sig':>6}")
    print("-" * 79)
    for corr in summary_stats['correlations']:
        sig = corr['significance_level'] if corr['significant'] else ''
        print(f"{corr['factor_label'][:28]:<30} {corr['outcome_label'][:23]:<25} {corr['r']:>8.3f} {corr['p']:>10.4f} {sig:>6}")
    
    print("\n* p < 0.05, ** p < 0.01, *** p < 0.001")
    
    return complete_data


if __name__ == "__main__":
    data = main()
