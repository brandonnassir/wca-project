"""
Westchester County Education Outcomes Analysis
Statistical Analysis: Correlations between Socio-Economic Factors and Educational Outcomes

This script analyzes correlations between:
- Socio-economic factors: Median Income, Domestic Violence, People Poverty, Children Poverty, Per Student Spending
- Educational outcomes: Suspension Rate, Grade 3 Performance, High School Graduation Rate
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from scipy.stats import pearsonr, spearmanr
import warnings
warnings.filterwarnings('ignore')

# Set style for visualizations
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['axes.labelsize'] = 10

# Define color palette
COLORS = {
    'median_income': '#2E86AB',
    'domestic_violence': '#A23B72',
    'people_poverty': '#F18F01',
    'children_poverty': '#C73E1D',
    'per_student_spending': '#3B1F2B'
}

def load_data(filepath):
    """Load and prepare the dataset."""
    df = pd.read_csv(filepath)
    print(f"Dataset loaded: {len(df)} municipalities")
    print(f"Columns: {list(df.columns)}\n")
    return df

def calculate_correlation(x, y, x_name, y_name):
    """
    Calculate Pearson and Spearman correlations with p-values.
    Returns a dictionary with correlation statistics.
    """
    # Remove NaN values
    mask = ~(np.isnan(x) | np.isnan(y))
    x_clean = x[mask]
    y_clean = y[mask]
    
    if len(x_clean) < 3:
        return {
            'x_name': x_name,
            'y_name': y_name,
            'n': len(x_clean),
            'pearson_r': np.nan,
            'pearson_p': np.nan,
            'spearman_r': np.nan,
            'spearman_p': np.nan,
            'slope': np.nan,
            'intercept': np.nan,
            'r_squared': np.nan,
            'std_err': np.nan,
            'valid': False
        }
    
    # Pearson correlation
    pearson_r, pearson_p = pearsonr(x_clean, y_clean)
    
    # Spearman correlation (rank-based, more robust to outliers)
    spearman_r, spearman_p = spearmanr(x_clean, y_clean)
    
    # Linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(x_clean, y_clean)
    
    return {
        'x_name': x_name,
        'y_name': y_name,
        'n': len(x_clean),
        'pearson_r': pearson_r,
        'pearson_p': pearson_p,
        'spearman_r': spearman_r,
        'spearman_p': spearman_p,
        'slope': slope,
        'intercept': intercept,
        'r_squared': r_value**2,
        'std_err': std_err,
        'valid': True
    }

def interpret_correlation(r):
    """Interpret the strength of correlation."""
    r_abs = abs(r)
    if r_abs < 0.1:
        strength = "negligible"
    elif r_abs < 0.3:
        strength = "weak"
    elif r_abs < 0.5:
        strength = "moderate"
    elif r_abs < 0.7:
        strength = "strong"
    else:
        strength = "very strong"
    
    direction = "positive" if r > 0 else "negative"
    return f"{strength} {direction}"

def interpret_significance(p):
    """Interpret statistical significance."""
    if p < 0.001:
        return "highly significant (p < 0.001)"
    elif p < 0.01:
        return "very significant (p < 0.01)"
    elif p < 0.05:
        return "significant (p < 0.05)"
    elif p < 0.1:
        return "marginally significant (p < 0.1)"
    else:
        return "not significant (p >= 0.1)"

def format_results(results):
    """Format correlation results as readable text."""
    output = []
    output.append("=" * 80)
    output.append(f"CORRELATION ANALYSIS: {results['x_name']} vs {results['y_name']}")
    output.append("=" * 80)
    
    if not results['valid']:
        output.append("Insufficient data for analysis (n < 3)")
        return "\n".join(output)
    
    output.append(f"\nSample Size: n = {results['n']}")
    output.append("\n--- Correlation Coefficients ---")
    output.append(f"Pearson r:  {results['pearson_r']:.4f}  ({interpret_correlation(results['pearson_r'])})")
    output.append(f"            {interpret_significance(results['pearson_p'])}")
    output.append(f"Spearman ρ: {results['spearman_r']:.4f}  ({interpret_correlation(results['spearman_r'])})")
    output.append(f"            {interpret_significance(results['spearman_p'])}")
    
    output.append("\n--- Linear Regression ---")
    output.append(f"Equation: y = {results['slope']:.6f}x + {results['intercept']:.4f}")
    output.append(f"R-squared: {results['r_squared']:.4f} ({results['r_squared']*100:.1f}% of variance explained)")
    output.append(f"Standard Error: {results['std_err']:.6f}")
    
    output.append("\n--- Interpretation ---")
    if results['pearson_p'] < 0.05:
        output.append(f"✓ There IS a statistically significant correlation between")
        output.append(f"  {results['x_name']} and {results['y_name']}.")
        if results['pearson_r'] > 0:
            output.append(f"  As {results['x_name']} increases, {results['y_name']} tends to increase.")
        else:
            output.append(f"  As {results['x_name']} increases, {results['y_name']} tends to decrease.")
    else:
        output.append(f"✗ There is NO statistically significant correlation between")
        output.append(f"  {results['x_name']} and {results['y_name']} at α = 0.05.")
    
    return "\n".join(output)

def create_scatter_plot(df, x_col, y_col, x_label, y_label, color, ax):
    """Create a scatter plot with regression line."""
    # Get clean data
    mask = ~(df[x_col].isna() | df[y_col].isna())
    x = df.loc[mask, x_col].values
    y = df.loc[mask, y_col].values
    
    if len(x) < 3:
        ax.text(0.5, 0.5, 'Insufficient Data', ha='center', va='center', transform=ax.transAxes)
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        return
    
    # Scatter plot
    ax.scatter(x, y, color=color, alpha=0.6, edgecolors='white', linewidth=0.5, s=60)
    
    # Regression line
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    x_line = np.linspace(x.min(), x.max(), 100)
    y_line = slope * x_line + intercept
    ax.plot(x_line, y_line, color=color, linewidth=2, linestyle='--', alpha=0.8)
    
    # Add correlation info
    r, p = pearsonr(x, y)
    sig_marker = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
    ax.text(0.05, 0.95, f'r = {r:.3f}{sig_marker}\nR² = {r_value**2:.3f}\nn = {len(x)}',
            transform=ax.transAxes, fontsize=9, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)

def run_analysis(df):
    """Run complete correlation analysis."""
    
    # Define variables
    socio_economic_factors = {
        'median_income_avg': ('Median Household Income ($)', 'median_income'),
        'domestic_violence_2022': ('Domestic Violence Reports (2022)', 'domestic_violence'),
        'people_poverty_avg': ('People Living in Poverty (%)', 'people_poverty'),
        'children_poverty_avg': ('Children Living in Poverty (%)', 'children_poverty'),
        'per_student_spending_2022': ('Per Student Spending ($)', 'per_student_spending')
    }
    
    education_outcomes = {
        'suspension_rate_2022': 'Suspension Rate (2022)',
        'grade3_performance_avg': 'Grade 3 Performance (%)',
        'graduation_rate_avg': 'High School Graduation Rate (%)'
    }
    
    all_results = []
    
    # =========================================================================
    # TEXT OUTPUT
    # =========================================================================
    print("\n" + "=" * 80)
    print("WESTCHESTER COUNTY EDUCATION OUTCOMES ANALYSIS")
    print("Statistical Correlations: Socio-Economic Factors & Educational Outcomes")
    print("=" * 80)
    
    for factor_col, (factor_label, factor_key) in socio_economic_factors.items():
        print(f"\n\n{'#' * 80}")
        print(f"# ANALYSIS: {factor_label}")
        print(f"{'#' * 80}")
        
        for outcome_col, outcome_label in education_outcomes.items():
            results = calculate_correlation(
                df[factor_col].values,
                df[outcome_col].values,
                factor_label,
                outcome_label
            )
            results['factor_key'] = factor_key
            results['factor_col'] = factor_col
            results['outcome_col'] = outcome_col
            all_results.append(results)
            
            print("\n" + format_results(results))
    
    # =========================================================================
    # SUMMARY TABLE
    # =========================================================================
    print("\n\n" + "=" * 80)
    print("SUMMARY TABLE: All Correlations")
    print("=" * 80)
    print(f"\n{'Socio-Economic Factor':<35} {'Education Outcome':<30} {'Pearson r':<12} {'p-value':<12} {'Significant':<12}")
    print("-" * 101)
    
    for r in all_results:
        if r['valid']:
            sig = "Yes***" if r['pearson_p'] < 0.001 else "Yes**" if r['pearson_p'] < 0.01 else "Yes*" if r['pearson_p'] < 0.05 else "No"
            print(f"{r['x_name']:<35} {r['y_name']:<30} {r['pearson_r']:>10.4f}   {r['pearson_p']:>10.4f}   {sig:<12}")
        else:
            print(f"{r['x_name']:<35} {r['y_name']:<30} {'N/A':>10}   {'N/A':>10}   {'N/A':<12}")
    
    print("\n* p < 0.05, ** p < 0.01, *** p < 0.001")
    
    # =========================================================================
    # KEY FINDINGS
    # =========================================================================
    print("\n\n" + "=" * 80)
    print("KEY FINDINGS")
    print("=" * 80)
    
    significant_results = [r for r in all_results if r['valid'] and r['pearson_p'] < 0.05]
    significant_results.sort(key=lambda x: abs(x['pearson_r']), reverse=True)
    
    if significant_results:
        print("\nStatistically Significant Correlations (p < 0.05), ranked by strength:")
        print("-" * 70)
        for i, r in enumerate(significant_results, 1):
            direction = "↑" if r['pearson_r'] > 0 else "↓"
            print(f"{i}. {r['x_name']} {direction} {r['y_name']}")
            print(f"   r = {r['pearson_r']:.4f}, R² = {r['r_squared']:.4f}, p = {r['pearson_p']:.4f}")
    else:
        print("\nNo statistically significant correlations found at α = 0.05")
    
    return all_results

def create_visualizations(df, all_results):
    """Create all visualization plots."""
    
    # Define variables
    socio_economic_factors = {
        'median_income_avg': ('Median Household Income ($)', 'median_income'),
        'domestic_violence_2022': ('Domestic Violence Reports', 'domestic_violence'),
        'people_poverty_avg': ('People Living in Poverty (%)', 'people_poverty'),
        'children_poverty_avg': ('Children Living in Poverty (%)', 'children_poverty'),
        'per_student_spending_2022': ('Per Student Spending ($)', 'per_student_spending')
    }
    
    education_outcomes = {
        'suspension_rate_2022': 'Suspension Rate',
        'grade3_performance_avg': 'Grade 3 Performance',
        'graduation_rate_avg': 'Graduation Rate'
    }
    
    # =========================================================================
    # FIGURE 1: Individual scatter plots for each socio-economic factor
    # =========================================================================
    for factor_col, (factor_label, factor_key) in socio_economic_factors.items():
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        fig.suptitle(f'Educational Outcomes vs {factor_label}', fontsize=14, fontweight='bold')
        
        for ax, (outcome_col, outcome_label) in zip(axes, education_outcomes.items()):
            create_scatter_plot(df, factor_col, outcome_col, factor_label, outcome_label, 
                              COLORS[factor_key], ax)
        
        plt.tight_layout()
        filename = f'analysis/plots/{factor_key}_correlations.png'
        plt.savefig(filename, dpi=150, bbox_inches='tight', facecolor='white')
        print(f"Saved: {filename}")
        plt.close()
    
    # =========================================================================
    # FIGURE 2: Comprehensive grid of all correlations
    # =========================================================================
    fig, axes = plt.subplots(5, 3, figsize=(16, 22))
    fig.suptitle('Westchester County: Socio-Economic Factors vs Educational Outcomes\nCorrelation Analysis', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    row_labels = list(socio_economic_factors.keys())
    
    for i, (factor_col, (factor_label, factor_key)) in enumerate(socio_economic_factors.items()):
        for j, (outcome_col, outcome_label) in enumerate(education_outcomes.items()):
            ax = axes[i, j]
            create_scatter_plot(df, factor_col, outcome_col, factor_label, outcome_label, 
                              COLORS[factor_key], ax)
            
            # Add row label on left
            if j == 0:
                ax.set_ylabel(f'{factor_label}\n\n{outcome_label}', fontsize=9)
            
            # Add column label on top
            if i == 0:
                ax.set_title(outcome_label, fontsize=11, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('analysis/plots/all_correlations_grid.png', dpi=150, bbox_inches='tight', facecolor='white')
    print("Saved: analysis/plots/all_correlations_grid.png")
    plt.close()
    
    # =========================================================================
    # FIGURE 3: Correlation Heatmap
    # =========================================================================
    factor_cols = list(socio_economic_factors.keys())
    outcome_cols = list(education_outcomes.keys())
    
    # Build correlation matrix
    corr_matrix = np.zeros((len(factor_cols), len(outcome_cols)))
    p_matrix = np.zeros((len(factor_cols), len(outcome_cols)))
    
    for i, f_col in enumerate(factor_cols):
        for j, o_col in enumerate(outcome_cols):
            mask = ~(df[f_col].isna() | df[o_col].isna())
            if mask.sum() >= 3:
                r, p = pearsonr(df.loc[mask, f_col], df.loc[mask, o_col])
                corr_matrix[i, j] = r
                p_matrix[i, j] = p
            else:
                corr_matrix[i, j] = np.nan
                p_matrix[i, j] = np.nan
    
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Create heatmap
    im = ax.imshow(corr_matrix, cmap='RdBu_r', aspect='auto', vmin=-1, vmax=1)
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label('Pearson Correlation (r)', fontsize=11)
    
    # Set tick labels
    factor_labels = [socio_economic_factors[c][0] for c in factor_cols]
    outcome_labels = [education_outcomes[c] for c in outcome_cols]
    
    ax.set_xticks(range(len(outcome_cols)))
    ax.set_xticklabels(outcome_labels, rotation=45, ha='right', fontsize=10)
    ax.set_yticks(range(len(factor_cols)))
    ax.set_yticklabels(factor_labels, fontsize=10)
    
    # Add correlation values as text
    for i in range(len(factor_cols)):
        for j in range(len(outcome_cols)):
            if not np.isnan(corr_matrix[i, j]):
                sig = "***" if p_matrix[i, j] < 0.001 else "**" if p_matrix[i, j] < 0.01 else "*" if p_matrix[i, j] < 0.05 else ""
                text_color = 'white' if abs(corr_matrix[i, j]) > 0.5 else 'black'
                ax.text(j, i, f'{corr_matrix[i, j]:.2f}{sig}', ha='center', va='center', 
                       fontsize=11, color=text_color, fontweight='bold')
    
    ax.set_title('Correlation Heatmap: Socio-Economic Factors vs Educational Outcomes\n* p<0.05, ** p<0.01, *** p<0.001', 
                 fontsize=13, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('analysis/plots/correlation_heatmap.png', dpi=150, bbox_inches='tight', facecolor='white')
    print("Saved: analysis/plots/correlation_heatmap.png")
    plt.close()
    
    # =========================================================================
    # FIGURE 4: Bar chart of correlation strengths
    # =========================================================================
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Prepare data for bar chart
    labels = []
    correlations = []
    colors = []
    significances = []
    
    for r in all_results:
        if r['valid']:
            labels.append(f"{r['x_name'].split('(')[0].strip()}\nvs\n{r['y_name'].split('(')[0].strip()}")
            correlations.append(r['pearson_r'])
            colors.append(COLORS[r['factor_key']])
            significances.append(r['pearson_p'] < 0.05)
    
    x_pos = np.arange(len(labels))
    bars = ax.bar(x_pos, correlations, color=colors, alpha=0.7, edgecolor='black', linewidth=0.5)
    
    # Add significance markers
    for i, (bar, sig) in enumerate(zip(bars, significances)):
        if sig:
            height = bar.get_height()
            offset = 0.02 if height > 0 else -0.04
            ax.text(bar.get_x() + bar.get_width()/2., height + offset, '*', 
                   ha='center', va='bottom' if height > 0 else 'top', fontsize=14, fontweight='bold')
    
    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax.axhline(y=0.3, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
    ax.axhline(y=-0.3, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
    
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=7, rotation=0)
    ax.set_ylabel('Pearson Correlation (r)', fontsize=11)
    ax.set_title('Correlation Strengths: Socio-Economic Factors vs Educational Outcomes\n(* indicates p < 0.05)', 
                 fontsize=13, fontweight='bold')
    ax.set_ylim(-1, 1)
    
    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=COLORS[key], label=label.split('(')[0].strip(), alpha=0.7) 
                      for key, (label, _) in zip(COLORS.keys(), 
                          [('Median Income', ''), ('Domestic Violence', ''), 
                           ('People Poverty', ''), ('Children Poverty', ''), 
                           ('Per Student Spending', '')])]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=9)
    
    plt.tight_layout()
    plt.savefig('analysis/plots/correlation_bar_chart.png', dpi=150, bbox_inches='tight', facecolor='white')
    print("Saved: analysis/plots/correlation_bar_chart.png")
    plt.close()

def save_results_to_file(all_results, filepath):
    """Save detailed results to a text file."""
    
    with open(filepath, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("WESTCHESTER COUNTY EDUCATION OUTCOMES ANALYSIS\n")
        f.write("Statistical Correlations: Socio-Economic Factors & Educational Outcomes\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("ANALYSIS DATE: Generated by regression.py\n")
        f.write("DATA SOURCE: master_dataset.csv\n\n")
        
        # Write all detailed results
        for r in all_results:
            f.write(format_results(r) + "\n\n")
        
        # Summary table
        f.write("\n" + "=" * 80 + "\n")
        f.write("SUMMARY TABLE: All Correlations\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"{'Socio-Economic Factor':<35} {'Education Outcome':<30} {'Pearson r':<12} {'p-value':<12} {'Sig.':<8}\n")
        f.write("-" * 97 + "\n")
        
        for r in all_results:
            if r['valid']:
                sig = "***" if r['pearson_p'] < 0.001 else "**" if r['pearson_p'] < 0.01 else "*" if r['pearson_p'] < 0.05 else ""
                f.write(f"{r['x_name']:<35} {r['y_name']:<30} {r['pearson_r']:>10.4f}   {r['pearson_p']:>10.4f}   {sig:<8}\n")
        
        f.write("\n* p < 0.05, ** p < 0.01, *** p < 0.001\n")
        
        # Key findings
        f.write("\n\n" + "=" * 80 + "\n")
        f.write("KEY FINDINGS\n")
        f.write("=" * 80 + "\n\n")
        
        significant_results = [r for r in all_results if r['valid'] and r['pearson_p'] < 0.05]
        significant_results.sort(key=lambda x: abs(x['pearson_r']), reverse=True)
        
        if significant_results:
            f.write("Statistically Significant Correlations (p < 0.05), ranked by strength:\n")
            f.write("-" * 70 + "\n")
            for i, r in enumerate(significant_results, 1):
                direction = "↑" if r['pearson_r'] > 0 else "↓"
                f.write(f"{i}. {r['x_name']} {direction} {r['y_name']}\n")
                f.write(f"   r = {r['pearson_r']:.4f}, R² = {r['r_squared']:.4f}, p = {r['pearson_p']:.4f}\n\n")
        else:
            f.write("No statistically significant correlations found at α = 0.05\n")
        
        # Interpretation guide
        f.write("\n\n" + "=" * 80 + "\n")
        f.write("INTERPRETATION GUIDE\n")
        f.write("=" * 80 + "\n\n")
        f.write("Correlation Strength (|r|):\n")
        f.write("  0.0 - 0.1: Negligible\n")
        f.write("  0.1 - 0.3: Weak\n")
        f.write("  0.3 - 0.5: Moderate\n")
        f.write("  0.5 - 0.7: Strong\n")
        f.write("  0.7 - 1.0: Very Strong\n\n")
        f.write("Statistical Significance:\n")
        f.write("  p < 0.05:  Significant (95% confidence)\n")
        f.write("  p < 0.01:  Very Significant (99% confidence)\n")
        f.write("  p < 0.001: Highly Significant (99.9% confidence)\n\n")
        f.write("R-squared (R²):\n")
        f.write("  Represents the proportion of variance in the dependent variable\n")
        f.write("  that is predictable from the independent variable.\n")
        f.write("  Example: R² = 0.25 means 25% of variance is explained by the model.\n")
    
    print(f"\nResults saved to: {filepath}")

def main():
    """Main execution function."""
    # Create plots directory if it doesn't exist
    import os
    os.makedirs('analysis/plots', exist_ok=True)
    
    # Load data
    print("Loading dataset...")
    df = load_data('data/master_dataset.csv')
    
    # Run correlation analysis
    print("\nRunning correlation analysis...")
    all_results = run_analysis(df)
    
    # Create visualizations
    print("\n\nGenerating visualizations...")
    create_visualizations(df, all_results)
    
    # Save results to file
    save_results_to_file(all_results, 'analysis/correlation_results.txt')
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print("\nOutput files generated:")
    print("  - analysis/correlation_results.txt (detailed text report)")
    print("  - analysis/plots/all_correlations_grid.png")
    print("  - analysis/plots/correlation_heatmap.png")
    print("  - analysis/plots/correlation_bar_chart.png")
    print("  - analysis/plots/[factor]_correlations.png (5 individual factor plots)")

if __name__ == "__main__":
    main()
