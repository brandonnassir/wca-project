"""
Westchester County Education Outcomes Dashboard
Interactive visualization of socio-economic factors and their impact on educational outcomes
"""

import dash
from dash import dcc, html, Input, Output, State, callback
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import json
import numpy as np
import os

# ============================================================================
# DATA LOADING
# ============================================================================

# Get the directory where this script is located (works on EB and locally)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

# Load datasets using absolute paths
df = pd.read_csv(os.path.join(DATA_DIR, 'master_dataset.csv'))
with open(os.path.join(DATA_DIR, 'regression_complete.json'), 'r') as f:
    regression_data = json.load(f)
with open(os.path.join(DATA_DIR, 'Municipal_Boundaries_.geojson'), 'r') as f:
    geojson = json.load(f)

# ============================================================================
# CONFIGURATION
# ============================================================================

# Refined color palette with warm neutrals
COLORS = {
    'primary': '#0F2942',       # Deep navy
    'primary_light': '#1A3D5C', # Navy light
    'secondary': '#456B8A',     # Steel blue
    'accent_teal': '#2DD4BF',   # Vibrant teal
    'accent_amber': '#F59E0B',  # Warm amber
    'accent_coral': '#F87171',  # Soft coral
    'accent_violet': '#8B5CF6', # Rich violet
    'success': '#10B981',       # Emerald green
    'warning': '#F59E0B',       # Amber
    'danger': '#EF4444',        # Red
    'text_primary': '#1E293B',
    'text_secondary': '#475569',
    'text_muted': '#94A3B8',
    'border_light': '#E2E8F0',
    'border_medium': '#CBD5E1',
    'bg_cream': '#FAFAF8',
    'bg_warm': '#F8F7F4',
    'white': '#FFFFFF'
}

# ============================================================================
# GLOSSARY DEFINITIONS
# ============================================================================

GLOSSARY = {
    'statistical_terms': {
        'r': {
            'name': 'Correlation Coefficient (r)',
            'definition': 'A measure of strength in the correlation between two variables, for example: Poverty Rate vs Suspension Rate.',
            'interpretation': [
                {'range': '0.7 to 1.0', 'strength': 'Very Strong', 'color': '#059669'},
                {'range': '0.5 to 0.7', 'strength': 'Strong', 'color': '#10B981'},
                {'range': '0.3 to 0.5', 'strength': 'Moderate', 'color': '#F59E0B'},
                {'range': '0.1 to 0.3', 'strength': 'Weak', 'color': '#F87171'},
                {'range': '0 to 0.1', 'strength': 'Negligible', 'color': '#94A3B8'},
            ],
            'note': 'Positive values indicate variables move together; negative values indicate they move in opposite directions.'
        },
        'r_squared': {
            'name': 'R-Squared (R²)',
            'definition': 'The proportion of variance in the outcome variable that is explained by the predictor variable. Expressed as a decimal from 0 to 1.',
            'interpretation': [
                {'range': '0.7 to 1.0', 'meaning': 'Excellent explanatory power', 'color': '#059669'},
                {'range': '0.5 to 0.7', 'meaning': 'Good explanatory power', 'color': '#10B981'},
                {'range': '0.3 to 0.5', 'meaning': 'Moderate explanatory power', 'color': '#F59E0B'},
                {'range': '0.1 to 0.3', 'meaning': 'Weak explanatory power', 'color': '#F87171'},
                {'range': '0 to 0.1', 'meaning': 'Very weak explanatory power', 'color': '#94A3B8'},
            ],
            'note': 'For example, R² = 0.45 means 45% of the variation in the outcome can be explained by the factor being analyzed.'
        }
    },
    'metrics': {
        'median': {
            'name': 'Median',
            'definition': 'The mid-point of a set of values. Half the values are above the median and half are below. Unlike the average (mean), the median is not affected by extreme values.'
        },
        'percent': {
            'name': 'Percent',
            'definition': 'The portion of the whole represented by any given value. The whole is 100%, and the percent of any given value is its relationship to 100%.'
        },
        'rate': {
            'name': 'Rate',
            'definition': 'The relationship between two values. For example, crime rate per 10,000 residents expresses the number of crimes relative to population size, allowing fair comparisons between areas of different sizes.'
        },
        'poverty_level': {
            'name': 'Poverty Level',
            'definition': 'The federal poverty threshold established by the Census Bureau. In 2020, the threshold for a four-person family with two children was $26,246. Eligibility for assistance programs is often based on multiples of this level (e.g., 125% or 165%).'
        }
    },
    'variables': {
        'suspension_rate': {
            'name': 'Suspension Rate',
            'definition': 'The number of students who were suspended from school for at least one full day, expressed as a percentage of total enrollment.'
        },
        'grade3_performance': {
            'name': 'Grade 3 Performance',
            'definition': 'The percent of students tested who met or exceeded the state standard on the NYS Grade 3 English exam, broken down by race/ethnicity. Students are scored from level 1 to 4, with levels 3 and 4 considered passing (meeting the state standard).'
        },
        'graduation_rate': {
            'name': 'High School Graduation Rate',
            'definition': 'The number of students graduating after four years of high school (measured through August of the graduation year), as a percentage of their cohort, broken down by race/ethnicity. The cohort is the class of ninth-graders beginning high school in the same academic year.'
        },
        'median_income': {
            'name': 'Median Household Income',
            'definition': 'Median household income, inflated to 2022 dollars, broken down by race/ethnicity. Half of incomes are below the median and half are above.'
        },
        'children_poverty': {
            'name': 'Child Poverty Rate',
            'definition': 'The number of children under 18 living below the federally defined poverty line, expressed as a percentage of all children under 18, reported by racial/ethnic groups. Poverty thresholds vary by family composition and year. In 2020, the threshold for a four-person family with two children was $26,246.'
        },
        'domestic_violence': {
            'name': 'Domestic Violence Count',
            'definition': 'The number of reported victims of domestic violence per 10,000 residents. Domestic violence includes assaults, sex offenses, and violations of orders of protection among any family members (not just spouses or intimate partners).'
        },
        'per_student_spending': {
            'name': 'Per Student Spending',
            'definition': 'Total spending by public school districts in a county, divided by total pupils. This represents the average investment in education per student.'
        },
        'ap_exam_score': {
            'name': 'AP Exam Score',
            'definition': 'Average Advanced Placement (AP) exam score by municipality. AP exams are scored on a scale of 1-5, with 3 or higher generally considered passing for college credit.'
        }
    }
}

# Factor configuration with refined color scales
FACTORS = {
    'median_income': {
        'column': 'median_income_avg',
        'label': 'Median Household Income',
        'short_label': 'Median Income',
        'format': '${:,.0f}',
        'color': '#0F2942',
        'color_light': '#E8EEF4',
        'colorscale': [[0, '#EDF2F7'], [0.25, '#C3D5E8'], [0.5, '#6B9DC4'], [0.75, '#2A5478'], [1, '#0F2942']],
        'columns': [
            {'value': 'median_income_avg', 'label': 'Overall Average'},
            {'value': 'median_income_asian', 'label': 'Asian'},
            {'value': 'median_income_black', 'label': 'Black'},
            {'value': 'median_income_hispanic', 'label': 'Hispanic'},
            {'value': 'median_income_white', 'label': 'White'}
        ]
    },
    'children_poverty': {
        'column': 'children_poverty_avg',
        'label': 'Children Living in Poverty',
        'short_label': 'Child Poverty',
        'format': '{:.1%}',
        'color': '#EF4444',
        'color_light': '#FEE2E2',
        'colorscale': [[0, '#FEF2F2'], [0.25, '#FECACA'], [0.5, '#F87171'], [0.75, '#EF4444'], [1, '#DC2626']],
        'columns': [
            {'value': 'children_poverty_avg', 'label': 'Overall Average'},
            {'value': 'children_poverty_asian', 'label': 'Asian'},
            {'value': 'children_poverty_black', 'label': 'Black'},
            {'value': 'children_poverty_hispanic', 'label': 'Hispanic'},
            {'value': 'children_poverty_white', 'label': 'White'}
        ]
    },
    'domestic_violence': {
        'column': 'domestic_violence_2022',
        'label': 'Domestic Violence Reports',
        'short_label': 'Domestic Violence',
        'format': '{:.0f}',
        'color': '#8B5CF6',
        'color_light': '#EDE9FE',
        'colorscale': [[0, '#F5F3FF'], [0.25, '#DDD6FE'], [0.5, '#A78BFA'], [0.75, '#8B5CF6'], [1, '#7C3AED']],
        'columns': [
            {'value': 'domestic_violence_2022', 'label': '2022 Reports'}
        ]
    },
    'per_student_spending': {
        'column': 'per_student_spending_2022',
        'label': 'Per Student Spending',
        'short_label': 'Per Student Spending',
        'format': '${:,.0f}',
        'color': '#10B981',
        'color_light': '#D1FAE5',
        'colorscale': [[0, '#ECFDF5'], [0.25, '#A7F3D0'], [0.5, '#34D399'], [0.75, '#10B981'], [1, '#059669']],
        'columns': [
            {'value': 'per_student_spending_2022', 'label': '2022 Spending'}
        ]
    }
}

OUTCOMES = {
    'suspension_rate': {
        'column': 'suspension_rate_2022',
        'label': 'Suspension Rate',
        'short_label': 'Suspension Rate',
        'format': '{:.1%}',
        'color': '#F87171'
    },
    'grade3_performance': {
        'column': 'grade3_performance_avg',
        'label': 'Grade 3 Performance',
        'short_label': 'Grade 3 Performance',
        'format': '{:.1%}',
        'color': '#3B82F6'
    },
    'graduation_rate': {
        'column': 'graduation_rate_avg',
        'label': 'Graduation Rate',
        'short_label': 'Graduation Rate',
        'format': '{:.1%}',
        'color': '#10B981'
    },
    'ap_exam_score': {
        'column': 'avg_score',
        'label': 'Average AP Exam Score',
        'short_label': 'AP Exam Score',
        'format': '{:.2f}',
        'color': '#F59E0B'
    }
}

# Key Takeaways - Summary findings from the analysis
KEY_TAKEAWAYS = [
    {
        'title': 'Income Strongly Predicts Educational Success',
        'summary': 'Median household income shows the strongest positive correlation with educational outcomes including graduation rates and Grade 3 performance.',
        'number': '01',
        'color': '#0F2942'
    },
    {
        'title': 'Poverty Creates Barriers to Achievement',
        'summary': 'Higher child poverty rates are associated with lower academic performance and higher suspension rates, highlighting the need for targeted support.',
        'number': '02',
        'color': '#0F2942'
    },
    {
        'title': 'Spending Impact Varies by Outcome',
        'summary': 'Per-student spending shows mixed relationships with outcomes, suggesting that how resources are allocated may matter as much as the amount spent.',
        'number': '03',
        'color': '#0F2942'
    },
    {
        'title': 'Community Factors Influence Schools',
        'summary': 'Domestic violence rates correlate with lower educational outcomes, demonstrating how community wellbeing affects student success.',
        'number': '04',
        'color': '#0F2942'
    }
]

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def format_value(value, format_str):
    """Format a value using the given format string."""
    if pd.isna(value):
        return 'N/A'
    try:
        if '{:.1%}' in format_str or '{:.0%}' in format_str:
            return format_str.format(value)
        elif '${' in format_str:
            return format_str.format(value)
        else:
            return format_str.format(value)
    except:
        return str(value)

def get_correlation_stats(factor_key, outcome_key):
    """Get correlation statistics for a factor-outcome pair."""
    factor_data = regression_data['factor_data'].get(factor_key, {})
    outcome_data = factor_data.get('outcomes', {}).get(outcome_key, {})
    regression = outcome_data.get('regression', {})
    return regression

def create_choropleth(factor_key, column=None):
    """Create a choropleth map for the selected factor."""
    factor = FACTORS[factor_key]
    col = column if column else factor['column']
    
    df_map = df.dropna(subset=[col]).copy()
    
    fig = go.Figure(go.Choroplethmapbox(
        geojson=geojson,
        locations=df_map['OBJECTID'],
        z=df_map[col],
        featureidkey="properties.OBJECTID",
        colorscale=factor['colorscale'],
        marker_opacity=0.88,
        marker_line_width=1.5,
        marker_line_color='#FFFFFF',
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>" +
            f"{factor['label']}: %{{z:,.2f}}<br>" +
            "<extra></extra>"
        ),
        customdata=df_map[['Municipality']].values,
        colorbar=dict(
            title=dict(text=factor['short_label'], font=dict(size=11, color='#1E293B', family='DM Sans, sans-serif')),
            tickfont=dict(size=10, color='#475569', family='Space Mono, monospace'),
            thickness=14,
            len=0.55,
            bgcolor='rgba(255,255,255,0.97)',
            bordercolor='#E2E8F0',
            borderwidth=1,
            x=1.02,
            outlinewidth=0
        )
    ))
    
    fig.update_layout(
        mapbox=dict(
            style="carto-positron",
            center={"lat": 41.12, "lon": -73.75},
            zoom=9.2
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=440,
        font=dict(family='DM Sans, sans-serif'),
        autosize=True
    )
    
    return fig

def create_scatter_plot(factor_key, outcome_key):
    """Create a scatter plot with regression line."""
    factor = FACTORS[factor_key]
    outcome = OUTCOMES[outcome_key]
    
    factor_data = regression_data['factor_data'].get(factor_key, {})
    outcome_data = factor_data.get('outcomes', {}).get(outcome_key, {})
    scatter_data = outcome_data.get('scatter', {})
    regression = outcome_data.get('regression', {})
    
    if not scatter_data:
        return go.Figure()
    
    x = scatter_data.get('x', [])
    y = scatter_data.get('y', [])
    municipalities = scatter_data.get('municipalities', [])
    
    # Determine if outcome is a percentage or numeric value
    is_percentage = '{:.1%}' in outcome['format'] or '{:.0%}' in outcome['format']
    
    # Format hover template based on outcome type
    if is_percentage:
        y_hover_format = f"{outcome['short_label']}: %{{y:.1%}}"
    else:
        y_hover_format = f"{outcome['short_label']}: %{{y:.2f}}"
    
    fig = go.Figure()
    
    # Scatter points with improved styling
    fig.add_trace(go.Scatter(
        x=x,
        y=y,
        mode='markers',
        marker=dict(
            size=11,
            color=factor['color'],
            opacity=0.8,
            line=dict(width=2, color='#FFFFFF'),
            symbol='circle'
        ),
        text=municipalities,
        hovertemplate=(
            "<b>%{text}</b><br>" +
            f"{factor['short_label']}: %{{x:,.0f}}<br>" +
            y_hover_format + "<br>" +
            "<extra></extra>"
        ),
        name='Municipalities'
    ))
    
    # Regression line with refined styling
    reg_line = regression.get('regression_line', {})
    if reg_line:
        fig.add_trace(go.Scatter(
            x=reg_line.get('x', []),
            y=reg_line.get('y', []),
            mode='lines',
            line=dict(color=factor['color'], width=2.5, dash='dot'),
            hoverinfo='skip',
            name='Trend Line',
            opacity=0.7
        ))
    
    r = regression.get('pearson_r', 0)
    r_sq = regression.get('r_squared', 0)
    sig = regression.get('significance_level', '')
    
    # Set y-axis tick format based on outcome type
    y_tickformat = '.0%' if is_percentage else '.2f'
    
    # Format annotation text
    annotation_text = f"r = {r:.3f}<br>R² = {r_sq:.3f}"
    
    fig.update_layout(
        xaxis=dict(
            title=dict(text=factor['label'], font=dict(size=12, color='#1E293B', family='DM Sans, sans-serif')),
            tickfont=dict(size=10, color='#64748B', family='Space Mono, monospace'),
            gridcolor='#F1F5F9',
            showgrid=True,
            zeroline=False,
            linecolor='#E2E8F0',
            linewidth=1
        ),
        yaxis=dict(
            title=dict(text=outcome['label'], font=dict(size=12, color='#1E293B', family='DM Sans, sans-serif')),
            tickfont=dict(size=10, color='#64748B', family='Space Mono, monospace'),
            tickformat=y_tickformat,
            gridcolor='#F1F5F9',
            showgrid=True,
            zeroline=False,
            linecolor='#E2E8F0',
            linewidth=1
        ),
        plot_bgcolor='#FAFAF8',
        paper_bgcolor='#FFFFFF',
        margin=dict(l=55, r=18, t=35, b=55),
        height=360,
        showlegend=False,
        font=dict(family='DM Sans, sans-serif'),
        autosize=True,
        annotations=[
            dict(
                x=0.02,
                y=0.98,
                xref='paper',
                yref='paper',
                text=annotation_text,
                showarrow=False,
                font=dict(size=11, color='#1E293B', family='Space Mono, monospace'),
                bgcolor='rgba(255,255,255,0.96)',
                bordercolor='#E2E8F0',
                borderwidth=1,
                borderpad=8,
                align='left'
            )
        ],
        hoverlabel=dict(
            bgcolor='#FFFFFF',
            bordercolor='#E2E8F0',
            font=dict(family='DM Sans, sans-serif', size=12, color='#1E293B')
        )
    )
    
    return fig

# ============================================================================
# DASH APP INITIALIZATION
# ============================================================================

app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        'https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=Space+Mono:wght@400;700&family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,600;0,9..144,700;1,9..144,400&display=swap'
    ],
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}]
)

app.title = "Education Outcomes Project - Education Outcomes Analysis"

# ============================================================================
# LAYOUT COMPONENTS
# ============================================================================

def create_glossary_section():
    """Create the glossary/definitions section."""
    return html.Div([
        # Header with toggle
        html.Div([
            html.Div([
                html.Div(style={
                    'width': '10px',
                    'height': '10px',
                    'borderRadius': '50%',
                    'background': 'linear-gradient(135deg, #0F2942 0%, #2A5478 100%)',
                    'marginRight': '14px'
                }),
                html.Span("Data Glossary", style={
                    'fontSize': '17px',
                    'fontWeight': '600',
                    'color': '#1E293B',
                    'fontFamily': 'Fraunces, serif'
                })
            ], style={'display': 'flex', 'alignItems': 'center'}),
            html.Button(
                id='glossary-toggle',
                children=[
                    html.Span("Show Definitions", id='glossary-toggle-text')
                ],
                style={
                    'background': 'linear-gradient(135deg, #0F2942 0%, #1A3D5C 100%)',
                    'color': '#FFFFFF',
                    'border': 'none',
                    'padding': '10px 20px',
                    'borderRadius': '8px',
                    'fontSize': '12px',
                    'fontWeight': '600',
                    'cursor': 'pointer',
                    'letterSpacing': '0.3px',
                    'transition': 'all 0.2s ease'
                }
            )
        ], style={
            'display': 'flex',
            'justifyContent': 'space-between',
            'alignItems': 'center',
            'marginBottom': '20px'
        }),
        
        # Collapsible content
        html.Div(id='glossary-content', children=[
            # Correlation Coefficient Section
            html.Div([
                html.Div([
                    html.Span("r", style={
                        'fontFamily': 'Space Mono, monospace',
                        'fontSize': '18px',
                        'fontWeight': '700',
                        'color': '#0F2942',
                        'marginRight': '10px'
                    }),
                    html.Span("Correlation Coefficient", style={
                        'fontSize': '15px',
                        'fontWeight': '600',
                        'color': '#1E293B'
                    })
                ], style={'marginBottom': '10px'}),
                html.P("A measure of the strength and direction of the linear relationship between two variables. Values range from -1 to +1.", style={
                    'fontSize': '13px',
                    'color': '#475569',
                    'marginBottom': '14px',
                    'lineHeight': '1.6'
                }),
                html.Div([
                    html.Div("How to Interpret:", style={
                        'fontSize': '10px',
                        'fontWeight': '700',
                        'color': '#64748B',
                        'marginBottom': '10px',
                        'textTransform': 'uppercase',
                        'letterSpacing': '0.8px'
                    }),
                    html.Div([
                        html.Div([
                            html.Span("0.7 to 1.0", style={
                                'fontFamily': 'Space Mono, monospace',
                                'fontSize': '11px',
                                'color': '#64748B',
                                'width': '85px',
                                'display': 'inline-block'
                            }),
                            html.Span("Very Strong", style={
                                'fontSize': '12px',
                                'fontWeight': '600',
                                'color': '#059669',
                                'padding': '3px 10px',
                                'background': '#D1FAE5',
                                'borderRadius': '6px'
                            })
                        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '14px', 'marginBottom': '6px'}),
                        html.Div([
                            html.Span("0.5 to 0.7", style={
                                'fontFamily': 'Space Mono, monospace',
                                'fontSize': '11px',
                                'color': '#64748B',
                                'width': '85px',
                                'display': 'inline-block'
                            }),
                            html.Span("Strong", style={
                                'fontSize': '12px',
                                'fontWeight': '600',
                                'color': '#059669',
                                'padding': '3px 10px',
                                'background': '#D1FAE5',
                                'borderRadius': '6px'
                            })
                        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '14px', 'marginBottom': '6px'}),
                        html.Div([
                            html.Span("0.3 to 0.5", style={
                                'fontFamily': 'Space Mono, monospace',
                                'fontSize': '11px',
                                'color': '#64748B',
                                'width': '85px',
                                'display': 'inline-block'
                            }),
                            html.Span("Moderate", style={
                                'fontSize': '12px',
                                'fontWeight': '600',
                                'color': '#D97706',
                                'padding': '3px 10px',
                                'background': '#FEF3C7',
                                'borderRadius': '6px'
                            })
                        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '14px', 'marginBottom': '6px'}),
                        html.Div([
                            html.Span("0.1 to 0.3", style={
                                'fontFamily': 'Space Mono, monospace',
                                'fontSize': '11px',
                                'color': '#64748B',
                                'width': '85px',
                                'display': 'inline-block'
                            }),
                            html.Span("Weak", style={
                                'fontSize': '12px',
                                'fontWeight': '600',
                                'color': '#DC2626',
                                'padding': '3px 10px',
                                'background': '#FEE2E2',
                                'borderRadius': '6px'
                            })
                        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '14px', 'marginBottom': '6px'}),
                        html.Div([
                            html.Span("0 to 0.1", style={
                                'fontFamily': 'Space Mono, monospace',
                                'fontSize': '11px',
                                'color': '#64748B',
                                'width': '85px',
                                'display': 'inline-block'
                            }),
                            html.Span("Negligible", style={
                                'fontSize': '12px',
                                'fontWeight': '600',
                                'color': '#64748B',
                                'padding': '3px 10px',
                                'background': '#F1F5F9',
                                'borderRadius': '6px'
                            })
                        ], style={'display': 'flex', 'alignItems': 'center', 'gap': '14px', 'marginBottom': '6px'}),
                    ]),
                    html.P("Positive values indicate variables move together; negative values indicate they move in opposite directions.", style={
                        'fontSize': '11px',
                        'color': '#64748B',
                        'marginTop': '10px',
                        'fontStyle': 'italic',
                        'lineHeight': '1.5'
                    })
                ], className="interpretation-guide", style={
                    'background': '#F8F7F4',
                    'padding': '14px',
                    'borderRadius': '8px',
                    'border': '1px solid #E2E8F0'
                })
            ], style={'marginBottom': '24px'}),
            
            # Variable Definitions Section
            html.Div([
                html.H4("Variable Definitions", style={
                    'fontSize': '15px',
                    'fontWeight': '600',
                    'color': '#0F2942',
                    'marginBottom': '18px',
                    'borderBottom': '2px solid #2DD4BF',
                    'paddingBottom': '10px',
                    'fontFamily': 'DM Sans, sans-serif'
                }),
                html.Div([
                    html.Div([
                        html.Div([
                            html.Span(GLOSSARY['variables'][key]['name'], style={
                                'fontSize': '13px',
                                'fontWeight': '600',
                                'color': '#1E293B'
                            })
                        ], style={'marginBottom': '6px'}),
                        html.P(GLOSSARY['variables'][key]['definition'], style={
                            'fontSize': '12px',
                            'color': '#475569',
                            'margin': '0',
                            'lineHeight': '1.55'
                        })
                    ], className="variable-definition", style={
                        'padding': '14px',
                        'background': '#F8F7F4',
                        'borderRadius': '8px',
                        'borderLeft': '4px solid #2DD4BF'
                    })
                    for key in ['median_income', 'children_poverty', 'domestic_violence', 'per_student_spending', 
                               'graduation_rate', 'grade3_performance', 'suspension_rate', 'ap_exam_score']
                ], style={'display': 'grid', 'gridTemplateColumns': 'repeat(auto-fit, minmax(300px, 1fr))', 'gap': '14px'})
            ])
        ], style={'display': 'none'})  # Hidden by default
    ], className="glossary-section")


def create_key_takeaways():
    """Create the key takeaways summary section."""
    return html.Div([
        html.Div([
            html.Div(style={
                'width': '12px',
                'height': '12px',
                'borderRadius': '50%',
                'background': 'linear-gradient(135deg, #2DD4BF 0%, #10B981 100%)',
                'marginRight': '14px'
            }),
            html.Span("Key Insights", style={
                'fontSize': '20px',
                'fontWeight': '700',
                'color': '#FFFFFF',
                'fontFamily': 'Fraunces, serif',
                'letterSpacing': '-0.02em'
            })
        ], style={
            'marginBottom': '24px',
            'display': 'flex',
            'alignItems': 'center'
        }),
        
        html.Div([
            html.Div([
                html.Div([
                    html.Div(takeaway['number'], style={
                        'fontSize': '28px',
                        'fontWeight': '700',
                        'color': takeaway['color'],
                        'fontFamily': 'Space Mono, monospace',
                        'marginBottom': '14px',
                        'opacity': '0.85'
                    }),
                    html.H4(takeaway['title'], style={
                        'fontSize': '15px',
                        'fontWeight': '600',
                        'color': '#1E293B',
                        'marginBottom': '10px',
                        'lineHeight': '1.35',
                        'fontFamily': 'DM Sans, sans-serif'
                    }),
                    html.P(takeaway['summary'], style={
                        'fontSize': '13px',
                        'color': '#64748B',
                        'margin': '0',
                        'lineHeight': '1.55'
                    })
                ], style={
                    'background': '#FFFFFF',
                    'padding': '24px',
                    'borderRadius': '12px',
                    'borderTop': f"4px solid {takeaway['color']}",
                    'boxShadow': '0 4px 12px rgba(15, 41, 66, 0.08)',
                    'height': '100%',
                    'transition': 'all 0.25s ease'
                })
            ], style={'flex': '1', 'minWidth': '220px'})
            for takeaway in KEY_TAKEAWAYS
        ], style={
            'display': 'flex',
            'gap': '18px',
            'flexWrap': 'wrap'
        })
    ], className="key-takeaways-section")


def create_sidebar():
    """Create the sidebar navigation."""
    return html.Div([
        # Logo and title
        html.Div([
            html.Div([
                html.Div(style={
                    'width': '40px',
                    'height': '40px',
                    'background': 'linear-gradient(135deg, #0F2942 0%, #1A3D5C 100%)',
                    'borderRadius': '10px',
                    'display': 'flex',
                    'alignItems': 'center',
                    'justifyContent': 'center',
                    'color': '#FFFFFF',
                    'fontSize': '15px',
                    'fontWeight': '700',
                    'fontFamily': 'Fraunces, serif',
                    'flexShrink': '0',
                    'boxShadow': '0 2px 8px rgba(15, 41, 66, 0.15)'
                }, children="WC"),
                html.Div([
                    html.Div("Education Outcomes", style={
                        'fontSize': '15px',
                        'fontWeight': '600',
                        'color': '#1E293B',
                        'lineHeight': '1.25',
                        'fontFamily': 'Fraunces, serif'
                    }),
                    html.Div("Westchester County", style={
                        'fontSize': '11px',
                        'color': '#64748B',
                        'lineHeight': '1.3',
                        'marginTop': '2px'
                    })
                ], style={'marginLeft': '14px'})
            ], style={'display': 'flex', 'alignItems': 'center'})
        ], className="sidebar-header", style={'marginBottom': '36px', 'paddingBottom': '24px', 'borderBottom': '1px solid #E2E8F0'}),
        
        # Correlation Summary (Quick stats) - First
        html.Div([
            html.Div("Correlation Summary", style={
                'fontSize': '10px',
                'fontWeight': '700',
                'color': '#94A3B8',
                'textTransform': 'uppercase',
                'letterSpacing': '1.2px',
                'marginBottom': '14px'
            }),
            html.Div(id='quick-stats', className="quick-stats-container")
        ], style={'marginBottom': '32px'}),
        
        # Map Legend and Strength Key side by side
        html.Div([
            # Map Legend section
            html.Div([
                html.Div("Map Legend", style={
                    'fontSize': '10px',
                    'fontWeight': '700',
                    'color': '#94A3B8',
                    'textTransform': 'uppercase',
                    'letterSpacing': '1.2px',
                    'marginBottom': '14px'
                }),
                html.Div(id='legend-container')
            ], style={'flex': '1', 'minWidth': '0'}),
            
            # Correlation Strength Key
            html.Div([
                html.Div("Strength Key", style={
                    'fontSize': '10px',
                    'fontWeight': '700',
                    'color': '#94A3B8',
                    'textTransform': 'uppercase',
                    'letterSpacing': '1.2px',
                    'marginBottom': '14px'
                }),
                html.Div([
                    html.Div([
                        html.Span("Very Strong", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#059669',
                            'padding': '2px 6px',
                            'background': '#D1FAE5',
                            'borderRadius': '4px',
                            'display': 'inline-block'
                        })
                    ], style={'marginBottom': '4px'}),
                    html.Div([
                        html.Span("Strong", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#059669',
                            'padding': '2px 6px',
                            'background': '#D1FAE5',
                            'borderRadius': '4px',
                            'display': 'inline-block'
                        })
                    ], style={'marginBottom': '4px'}),
                    html.Div([
                        html.Span("Moderate", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#D97706',
                            'padding': '2px 6px',
                            'background': '#FEF3C7',
                            'borderRadius': '4px',
                            'display': 'inline-block'
                        })
                    ], style={'marginBottom': '4px'}),
                    html.Div([
                        html.Span("Weak", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#DC2626',
                            'padding': '2px 6px',
                            'background': '#FEE2E2',
                            'borderRadius': '4px',
                            'display': 'inline-block'
                        })
                    ], style={'marginBottom': '4px'}),
                    html.Div([
                        html.Span("Negligible", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#64748B',
                            'padding': '2px 6px',
                            'background': '#F1F5F9',
                            'borderRadius': '4px',
                            'display': 'inline-block'
                        })
                    ])
                ])
            ], style={'flex': '1', 'minWidth': '0'})
        ], style={'display': 'flex', 'gap': '16px'})
    ], className="sidebar")

def create_main_content():
    """Create the main content area."""
    return html.Div([
        # Header
        html.Div([
            html.Div([
                html.H1("Westchester County Education Analysis", style={
                    'fontSize': '24px',
                    'fontWeight': '700',
                    'color': '#1E293B',
                    'margin': '0',
                    'marginBottom': '6px',
                    'fontFamily': 'Fraunces, serif',
                    'letterSpacing': '-0.02em'
                }),
                html.P("Analyzing correlations between socio-economic factors and educational outcomes", style={
                    'fontSize': '14px',
                    'color': '#64748B',
                    'margin': '0'
                })
            ]),
        ], style={'marginBottom': '28px'}),
        
        # Factor tabs with info buttons
        html.Div([
            html.Div([
                # Tabs row with info buttons
                html.Div([
                    # Median Income tab with info
                    html.Div([
                        html.Button(
                            'Median Income',
                            id='tab-median-income',
                            className='factor-tab-btn',
                            n_clicks=0,
                            style={
                                'padding': '12px 18px',
                                'border': 'none',
                                'borderBottom': '3px solid #0F2942',
                                'fontWeight': '600',
                                'fontSize': '13px',
                                'backgroundColor': 'transparent',
                                'color': '#0F2942',
                                'cursor': 'pointer',
                                'whiteSpace': 'nowrap'
                            }
                        ),
                        html.Span(
                            'i',
                            id='info-median-income',
                            style={
                                'display': 'inline-flex',
                                'alignItems': 'center',
                                'justifyContent': 'center',
                                'width': '16px',
                                'height': '16px',
                                'borderRadius': '50%',
                                'backgroundColor': '#E2E8F0',
                                'color': '#64748B',
                                'fontSize': '10px',
                                'fontWeight': '700',
                                'cursor': 'pointer',
                                'marginLeft': '4px',
                                'fontStyle': 'italic'
                            }
                        ),
                        dbc.Tooltip(
                            GLOSSARY['variables']['median_income']['definition'],
                            target='info-median-income',
                            placement='bottom',
                            style={'fontSize': '12px'}
                        )
                    ], style={'display': 'inline-flex', 'alignItems': 'center'}),
                    
                    # Child Poverty tab with info
                    html.Div([
                        html.Button(
                            'Child Poverty',
                            id='tab-children-poverty',
                            className='factor-tab-btn',
                            n_clicks=0,
                            style={
                                'padding': '12px 18px',
                                'border': 'none',
                                'borderBottom': '3px solid transparent',
                                'fontWeight': '500',
                                'fontSize': '13px',
                                'backgroundColor': 'transparent',
                                'color': '#64748B',
                                'cursor': 'pointer',
                                'whiteSpace': 'nowrap'
                            }
                        ),
                        html.Span(
                            'i',
                            id='info-children-poverty',
                            style={
                                'display': 'inline-flex',
                                'alignItems': 'center',
                                'justifyContent': 'center',
                                'width': '16px',
                                'height': '16px',
                                'borderRadius': '50%',
                                'backgroundColor': '#E2E8F0',
                                'color': '#64748B',
                                'fontSize': '10px',
                                'fontWeight': '700',
                                'cursor': 'pointer',
                                'marginLeft': '4px',
                                'fontStyle': 'italic'
                            }
                        ),
                        dbc.Tooltip(
                            GLOSSARY['variables']['children_poverty']['definition'],
                            target='info-children-poverty',
                            placement='bottom',
                            style={'fontSize': '12px'}
                        )
                    ], style={'display': 'inline-flex', 'alignItems': 'center'}),
                    
                    # Domestic Violence tab with info
                    html.Div([
                        html.Button(
                            'Domestic Violence',
                            id='tab-domestic-violence',
                            className='factor-tab-btn',
                            n_clicks=0,
                            style={
                                'padding': '12px 18px',
                                'border': 'none',
                                'borderBottom': '3px solid transparent',
                                'fontWeight': '500',
                                'fontSize': '13px',
                                'backgroundColor': 'transparent',
                                'color': '#64748B',
                                'cursor': 'pointer',
                                'whiteSpace': 'nowrap'
                            }
                        ),
                        html.Span(
                            'i',
                            id='info-domestic-violence',
                            style={
                                'display': 'inline-flex',
                                'alignItems': 'center',
                                'justifyContent': 'center',
                                'width': '16px',
                                'height': '16px',
                                'borderRadius': '50%',
                                'backgroundColor': '#E2E8F0',
                                'color': '#64748B',
                                'fontSize': '10px',
                                'fontWeight': '700',
                                'cursor': 'pointer',
                                'marginLeft': '4px',
                                'fontStyle': 'italic'
                            }
                        ),
                        dbc.Tooltip(
                            GLOSSARY['variables']['domestic_violence']['definition'],
                            target='info-domestic-violence',
                            placement='bottom',
                            style={'fontSize': '12px'}
                        )
                    ], style={'display': 'inline-flex', 'alignItems': 'center'}),
                    
                    # Per Student Spending tab with info
                    html.Div([
                        html.Button(
                            'Per Student Spending',
                            id='tab-per-student-spending',
                            className='factor-tab-btn',
                            n_clicks=0,
                            style={
                                'padding': '12px 18px',
                                'border': 'none',
                                'borderBottom': '3px solid transparent',
                                'fontWeight': '500',
                                'fontSize': '13px',
                                'backgroundColor': 'transparent',
                                'color': '#64748B',
                                'cursor': 'pointer',
                                'whiteSpace': 'nowrap'
                            }
                        ),
                        html.Span(
                            'i',
                            id='info-per-student-spending',
                            style={
                                'display': 'inline-flex',
                                'alignItems': 'center',
                                'justifyContent': 'center',
                                'width': '16px',
                                'height': '16px',
                                'borderRadius': '50%',
                                'backgroundColor': '#E2E8F0',
                                'color': '#64748B',
                                'fontSize': '10px',
                                'fontWeight': '700',
                                'cursor': 'pointer',
                                'marginLeft': '4px',
                                'fontStyle': 'italic'
                            }
                        ),
                        dbc.Tooltip(
                            GLOSSARY['variables']['per_student_spending']['definition'],
                            target='info-per-student-spending',
                            placement='bottom',
                            style={'fontSize': '12px'}
                        )
                    ], style={'display': 'inline-flex', 'alignItems': 'center'}),
                ], style={'display': 'flex', 'gap': '8px', 'flexWrap': 'wrap'}),
                
                # Hidden store for selected factor
                dcc.Store(id='factor-tabs', data='median_income')
            ], style={'borderBottom': '1px solid #E2E8F0', 'marginBottom': '28px', 'paddingBottom': '0'})
        ], className="tab-parent"),
        
        # Content grid
        html.Div([
            # Left column - Map
            html.Div([
                html.Div([
                    html.Div([
                        html.Span(id='map-title', children="Median Household Income by Municipality", style={
                            'fontSize': '15px',
                            'fontWeight': '600',
                            'color': '#1E293B'
                        })
                    ], style={'flex': '1', 'minWidth': '0'}),
                    html.Div([
                        html.Div("View By", style={
                            'fontSize': '10px',
                            'fontWeight': '700',
                            'color': '#64748B',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.8px',
                            'marginRight': '10px'
                        }),
                        dcc.Dropdown(
                            id='column-selector',
                            options=[
                                {'label': 'Overall Average', 'value': 'median_income_avg'}
                            ],
                            value='median_income_avg',
                            clearable=False,
                            style={
                                'width': '170px',
                                'fontSize': '12px',
                                'minWidth': '150px'
                            }
                        )
                    ], className="view-by-container", style={'display': 'flex', 'alignItems': 'center', 'flexShrink': '0'})
                ], className="section-title map-header", style={
                    'display': 'flex',
                    'justifyContent': 'space-between',
                    'alignItems': 'center',
                    'marginBottom': '16px',
                    'paddingBottom': '12px',
                    'borderBottom': '1px solid #E2E8F0',
                    'flexWrap': 'wrap',
                    'gap': '14px'
                }),
                html.Div([
                    dcc.Graph(
                        id='choropleth-map',
                        config={'displayModeBar': False, 'scrollZoom': True},
                        style={'borderRadius': '10px', 'height': '100%', 'minHeight': '380px'}
                    )
                ], className="map-container", style={'minHeight': '380px'}),
                
                # Key insight card
                html.Div(id='insight-card', style={'marginTop': '18px'})
            ], className="map-column"),
            
            # Right column - Charts
            html.Div([
                html.Div([
                    html.Span("Correlation Analysis", style={
                        'fontSize': '15px',
                        'fontWeight': '600',
                        'color': '#1E293B'
                    })
                ], className="section-title"),
                
                # Outcome selector with info buttons
                html.Div([
                    html.Div("Education Outcome", style={
                        'fontSize': '10px',
                        'fontWeight': '700',
                        'color': '#64748B',
                        'marginBottom': '10px',
                        'textTransform': 'uppercase',
                        'letterSpacing': '0.8px'
                    }),
                    html.Div([
                        # Grade 3 Performance
                        html.Div([
                            html.Label([
                                dcc.RadioItems(
                                    id='outcome-grade3',
                                    options=[{'label': '', 'value': 'grade3_performance'}],
                                    value='grade3_performance',
                                    style={'display': 'inline-block', 'marginRight': '4px'}
                                ),
                                html.Span('Grade 3 Performance', style={'marginRight': '6px'}),
                                html.Span(
                                    'i',
                                    id='info-grade3-performance',
                                    style={
                                        'display': 'inline-flex',
                                        'alignItems': 'center',
                                        'justifyContent': 'center',
                                        'width': '14px',
                                        'height': '14px',
                                        'borderRadius': '50%',
                                        'backgroundColor': '#E2E8F0',
                                        'color': '#64748B',
                                        'fontSize': '9px',
                                        'fontWeight': '700',
                                        'cursor': 'pointer',
                                        'fontStyle': 'italic'
                                    }
                                ),
                            ], style={
                                'display': 'flex',
                                'alignItems': 'center',
                                'padding': '10px 16px',
                                'background': '#F8F7F4',
                                'borderRadius': '8px',
                                'cursor': 'pointer',
                                'fontSize': '12px',
                                'fontWeight': '500',
                                'color': '#475569',
                                'border': '1px solid #E2E8F0'
                            }),
                            dbc.Tooltip(
                                GLOSSARY['variables']['grade3_performance']['definition'],
                                target='info-grade3-performance',
                                placement='bottom',
                                style={'fontSize': '12px'}
                            )
                        ]),
                        
                        # Graduation Rate
                        html.Div([
                            html.Label([
                                dcc.RadioItems(
                                    id='outcome-graduation',
                                    options=[{'label': '', 'value': 'graduation_rate'}],
                                    value=None,
                                    style={'display': 'inline-block', 'marginRight': '4px'}
                                ),
                                html.Span('Graduation Rate', style={'marginRight': '6px'}),
                                html.Span(
                                    'i',
                                    id='info-graduation-rate',
                                    style={
                                        'display': 'inline-flex',
                                        'alignItems': 'center',
                                        'justifyContent': 'center',
                                        'width': '14px',
                                        'height': '14px',
                                        'borderRadius': '50%',
                                        'backgroundColor': '#E2E8F0',
                                        'color': '#64748B',
                                        'fontSize': '9px',
                                        'fontWeight': '700',
                                        'cursor': 'pointer',
                                        'fontStyle': 'italic'
                                    }
                                ),
                            ], style={
                                'display': 'flex',
                                'alignItems': 'center',
                                'padding': '10px 16px',
                                'background': '#F8F7F4',
                                'borderRadius': '8px',
                                'cursor': 'pointer',
                                'fontSize': '12px',
                                'fontWeight': '500',
                                'color': '#475569',
                                'border': '1px solid #E2E8F0'
                            }),
                            dbc.Tooltip(
                                GLOSSARY['variables']['graduation_rate']['definition'],
                                target='info-graduation-rate',
                                placement='bottom',
                                style={'fontSize': '12px'}
                            )
                        ]),
                        
                        # Suspension Rate
                        html.Div([
                            html.Label([
                                dcc.RadioItems(
                                    id='outcome-suspension',
                                    options=[{'label': '', 'value': 'suspension_rate'}],
                                    value=None,
                                    style={'display': 'inline-block', 'marginRight': '4px'}
                                ),
                                html.Span('Suspension Rate', style={'marginRight': '6px'}),
                                html.Span(
                                    'i',
                                    id='info-suspension-rate',
                                    style={
                                        'display': 'inline-flex',
                                        'alignItems': 'center',
                                        'justifyContent': 'center',
                                        'width': '14px',
                                        'height': '14px',
                                        'borderRadius': '50%',
                                        'backgroundColor': '#E2E8F0',
                                        'color': '#64748B',
                                        'fontSize': '9px',
                                        'fontWeight': '700',
                                        'cursor': 'pointer',
                                        'fontStyle': 'italic'
                                    }
                                ),
                            ], style={
                                'display': 'flex',
                                'alignItems': 'center',
                                'padding': '10px 16px',
                                'background': '#F8F7F4',
                                'borderRadius': '8px',
                                'cursor': 'pointer',
                                'fontSize': '12px',
                                'fontWeight': '500',
                                'color': '#475569',
                                'border': '1px solid #E2E8F0'
                            }),
                            dbc.Tooltip(
                                GLOSSARY['variables']['suspension_rate']['definition'],
                                target='info-suspension-rate',
                                placement='bottom',
                                style={'fontSize': '12px'}
                            )
                        ]),
                        
                        # AP Exam Score
                        html.Div([
                            html.Label([
                                dcc.RadioItems(
                                    id='outcome-ap',
                                    options=[{'label': '', 'value': 'ap_exam_score'}],
                                    value=None,
                                    style={'display': 'inline-block', 'marginRight': '4px'}
                                ),
                                html.Span('AP Exam Score', style={'marginRight': '6px'}),
                                html.Span(
                                    'i',
                                    id='info-ap-exam-score',
                                    style={
                                        'display': 'inline-flex',
                                        'alignItems': 'center',
                                        'justifyContent': 'center',
                                        'width': '14px',
                                        'height': '14px',
                                        'borderRadius': '50%',
                                        'backgroundColor': '#E2E8F0',
                                        'color': '#64748B',
                                        'fontSize': '9px',
                                        'fontWeight': '700',
                                        'cursor': 'pointer',
                                        'fontStyle': 'italic'
                                    }
                                ),
                            ], style={
                                'display': 'flex',
                                'alignItems': 'center',
                                'padding': '10px 16px',
                                'background': '#F8F7F4',
                                'borderRadius': '8px',
                                'cursor': 'pointer',
                                'fontSize': '12px',
                                'fontWeight': '500',
                                'color': '#475569',
                                'border': '1px solid #E2E8F0'
                            }),
                            dbc.Tooltip(
                                GLOSSARY['variables']['ap_exam_score']['definition'],
                                target='info-ap-exam-score',
                                placement='bottom',
                                style={'fontSize': '12px'}
                            )
                        ]),
                    ], style={'display': 'flex', 'gap': '10px', 'flexWrap': 'wrap'}),
                    
                    # Hidden store for selected outcome
                    dcc.Store(id='outcome-selector', data='grade3_performance')
                ], style={'marginBottom': '22px'}),
                
                # Scatter plot
                html.Div([
                    dcc.Graph(
                        id='scatter-plot',
                        config={'displayModeBar': False},
                        style={'height': '100%', 'minHeight': '320px'}
                    )
                ], className="chart-container", style={'minHeight': '320px'}),
                
                # Statistics cards
                html.Div(id='stats-cards', style={'marginTop': '18px'})
                
            ], className="chart-column")
        ], className="content-grid")
    ], className="main-content")

def create_hero():
    """Create the hero section with introductory text."""
    return html.Div([
        html.Div([
            html.Div([
                html.Div([
                    html.Span("Education Outcomes", style={
                        'fontWeight': '700',
                        'color': '#FFFFFF'
                    }),
                    html.Span(" Project", style={
                        'fontWeight': '400',
                        'color': 'rgba(255,255,255,0.7)'
                    })
                ], style={
                    'fontSize': '11px',
                    'textTransform': 'uppercase',
                    'letterSpacing': '2.5px',
                    'marginBottom': '20px'
                }),
                html.H1("Understanding How Socioeconomic Factors Shape Educational Outcomes", style={
                    'fontSize': '38px',
                    'fontWeight': '700',
                    'color': '#FFFFFF',
                    'margin': '0 0 24px 0',
                    'lineHeight': '1.2',
                    'maxWidth': '850px',
                    'fontFamily': 'Fraunces, serif',
                    'letterSpacing': '-0.02em'
                }),
                html.P(
                    "Educational success is an important component in assessing a child's overall wellbeing. "
                    "In this analysis, we use available data to determine how different socioeconomic factors "
                    "impact a child's educational success across Westchester County municipalities.",
                    style={
                        'fontSize': '17px',
                        'color': 'rgba(255,255,255,0.82)',
                        'margin': '0',
                        'lineHeight': '1.65',
                        'maxWidth': '680px'
                    }
                )
            ], style={'maxWidth': '950px'})
        ], className="hero-content")
    ], className="hero-section")

def create_sources():
    """Create the data sources footer section."""
    return html.Div([
        html.Div([
            html.Div([
                html.Div("Data Sources", style={
                    'fontSize': '10px',
                    'fontWeight': '700',
                    'color': '#64748B',
                    'textTransform': 'uppercase',
                    'letterSpacing': '1.2px',
                    'marginBottom': '14px'
                }),
                html.Div([
                    html.Div([
                        html.Div(style={
                            'width': '8px',
                            'height': '8px',
                            'borderRadius': '50%',
                            'background': 'linear-gradient(135deg, #0F2942 0%, #2A5478 100%)',
                            'marginTop': '5px',
                            'flexShrink': '0'
                        }),
                        html.Span("New York State Education Department", style={
                            'fontSize': '13px',
                            'color': '#475569'
                        })
                    ], className="source-item"),
                    html.Div([
                        html.Div(style={
                            'width': '8px',
                            'height': '8px',
                            'borderRadius': '50%',
                            'background': 'linear-gradient(135deg, #059669 0%, #10B981 100%)',
                            'marginTop': '5px',
                            'flexShrink': '0'
                        }),
                        html.Span("U.S. Census Bureau", style={
                            'fontSize': '13px',
                            'color': '#475569'
                        })
                    ], className="source-item"),
                    html.Div([
                        html.Div(style={
                            'width': '8px',
                            'height': '8px',
                            'borderRadius': '50%',
                            'background': 'linear-gradient(135deg, #7C3AED 0%, #8B5CF6 100%)',
                            'marginTop': '5px',
                            'flexShrink': '0'
                        }),
                        html.Span("New York State Division of Criminal Justice Services", style={
                            'fontSize': '13px',
                            'color': '#475569'
                        })
                    ], className="source-item")
                ], className="sources-list")
            ], style={'flex': '1'}),
            html.Div([
                html.Div("2026 Education Outcomes Project", style={
                    'fontSize': '12px',
                    'color': '#64748B',
                    'fontWeight': '500'
                }),
                html.Div("Westchester County Education Analysis", style={
                    'fontSize': '11px',
                    'color': '#94A3B8',
                    'marginTop': '5px'
                })
            ], className="sources-attribution")
        ], className="sources-content")
    ], className="sources-section")

# ============================================================================
# APP LAYOUT
# ============================================================================

app.layout = html.Div([
    # Hero Section
    create_hero(),
    
    # Key Takeaways Section (prominent summary)
    html.Div([
        html.Div([
            create_key_takeaways()
        ], style={'maxWidth': '1600px', 'margin': '0 auto'})
    ], className="key-takeaways-wrapper"),
    
    # Glossary Section
    html.Div([
        html.Div([
            create_glossary_section()
        ], style={'maxWidth': '1600px', 'margin': '0 auto'})
    ], className="glossary-wrapper"),
    
    # Main App Container
    html.Div([
        # Sidebar
        html.Div([
            create_sidebar()
        ], className="sidebar-wrapper"),
        
        # Main content
        html.Div([
            create_main_content()
        ], className="main-wrapper")
    ], className="app-container"),
    
    # Sources Footer
    create_sources()
])

# ============================================================================
# CALLBACKS
# ============================================================================

@app.callback(
    [Output('glossary-content', 'style'),
     Output('glossary-toggle-text', 'children')],
    [Input('glossary-toggle', 'n_clicks')],
    [State('glossary-content', 'style')]
)
def toggle_glossary(n_clicks, current_style):
    """Toggle the glossary section visibility."""
    if n_clicks is None:
        return {'display': 'none'}, "Show Definitions"
    
    if current_style and current_style.get('display') == 'none':
        return {'display': 'block'}, "Hide Definitions"
    else:
        return {'display': 'none'}, "Show Definitions"


# Factor tab button styles
FACTOR_TAB_COLORS = {
    'median_income': '#0F2942',
    'children_poverty': '#EF4444',
    'domestic_violence': '#8B5CF6',
    'per_student_spending': '#10B981'
}

@app.callback(
    [Output('factor-tabs', 'data'),
     Output('tab-median-income', 'style'),
     Output('tab-children-poverty', 'style'),
     Output('tab-domestic-violence', 'style'),
     Output('tab-per-student-spending', 'style')],
    [Input('tab-median-income', 'n_clicks'),
     Input('tab-children-poverty', 'n_clicks'),
     Input('tab-domestic-violence', 'n_clicks'),
     Input('tab-per-student-spending', 'n_clicks')],
    [State('factor-tabs', 'data')]
)
def update_factor_tabs(n1, n2, n3, n4, current_factor):
    """Update factor tabs based on button clicks."""
    ctx = dash.callback_context
    
    base_style = {
        'padding': '12px 18px',
        'border': 'none',
        'borderBottom': '3px solid transparent',
        'fontWeight': '500',
        'fontSize': '13px',
        'backgroundColor': 'transparent',
        'color': '#64748B',
        'cursor': 'pointer',
        'whiteSpace': 'nowrap'
    }
    
    def get_selected_style(color):
        return {
            'padding': '12px 18px',
            'border': 'none',
            'borderBottom': f'3px solid {color}',
            'fontWeight': '600',
            'fontSize': '13px',
            'backgroundColor': 'transparent',
            'color': color,
            'cursor': 'pointer',
            'whiteSpace': 'nowrap'
        }
    
    # Determine which button was clicked
    if not ctx.triggered:
        # Default to median_income on initial load
        selected = 'median_income'
    else:
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if button_id == 'tab-median-income':
            selected = 'median_income'
        elif button_id == 'tab-children-poverty':
            selected = 'children_poverty'
        elif button_id == 'tab-domestic-violence':
            selected = 'domestic_violence'
        elif button_id == 'tab-per-student-spending':
            selected = 'per_student_spending'
        else:
            selected = current_factor or 'median_income'
    
    styles = {
        'median_income': base_style.copy(),
        'children_poverty': base_style.copy(),
        'domestic_violence': base_style.copy(),
        'per_student_spending': base_style.copy()
    }
    
    styles[selected] = get_selected_style(FACTOR_TAB_COLORS[selected])
    
    return (
        selected,
        styles['median_income'],
        styles['children_poverty'],
        styles['domestic_violence'],
        styles['per_student_spending']
    )


@app.callback(
    [Output('outcome-selector', 'data'),
     Output('outcome-grade3', 'value'),
     Output('outcome-graduation', 'value'),
     Output('outcome-suspension', 'value'),
     Output('outcome-ap', 'value')],
    [Input('outcome-grade3', 'value'),
     Input('outcome-graduation', 'value'),
     Input('outcome-suspension', 'value'),
     Input('outcome-ap', 'value')],
    [State('outcome-selector', 'data')]
)
def update_outcome_selector(grade3, graduation, suspension, ap, current_outcome):
    """Update outcome selector based on radio button clicks."""
    ctx = dash.callback_context
    
    if not ctx.triggered:
        # Default on initial load
        return 'grade3_performance', 'grade3_performance', None, None, None
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if trigger_id == 'outcome-grade3' and grade3:
        return 'grade3_performance', 'grade3_performance', None, None, None
    elif trigger_id == 'outcome-graduation' and graduation:
        return 'graduation_rate', None, 'graduation_rate', None, None
    elif trigger_id == 'outcome-suspension' and suspension:
        return 'suspension_rate', None, None, 'suspension_rate', None
    elif trigger_id == 'outcome-ap' and ap:
        return 'ap_exam_score', None, None, None, 'ap_exam_score'
    
    # Maintain current selection if no valid trigger
    if current_outcome == 'grade3_performance':
        return current_outcome, 'grade3_performance', None, None, None
    elif current_outcome == 'graduation_rate':
        return current_outcome, None, 'graduation_rate', None, None
    elif current_outcome == 'suspension_rate':
        return current_outcome, None, None, 'suspension_rate', None
    elif current_outcome == 'ap_exam_score':
        return current_outcome, None, None, None, 'ap_exam_score'
    
    return 'grade3_performance', 'grade3_performance', None, None, None


@app.callback(
    [Output('column-selector', 'options'),
     Output('column-selector', 'value')],
    [Input('factor-tabs', 'data')]
)
def update_column_options(factor_key):
    """Update column selector options when factor changes."""
    if not factor_key:
        factor_key = 'median_income'
    factor = FACTORS[factor_key]
    options = [{'label': c['label'], 'value': c['value']} for c in factor['columns']]
    default_value = factor['column']
    return options, default_value

@app.callback(
    [Output('choropleth-map', 'figure'),
     Output('map-title', 'children'),
     Output('legend-container', 'children'),
     Output('quick-stats', 'children'),
     Output('insight-card', 'children')],
    [Input('factor-tabs', 'data'),
     Input('column-selector', 'value')]
)
def update_map(factor_key, selected_column):
    """Update the choropleth map and sidebar based on selected factor."""
    if not factor_key:
        factor_key = 'median_income'
    factor = FACTORS[factor_key]
    
    # Use selected column or default
    col = selected_column if selected_column else factor['column']
    
    fig = create_choropleth(factor_key, col)
    
    # Get column label for title
    col_label = next((c['label'] for c in factor['columns'] if c['value'] == col), 'Overall')
    map_title = f"{factor['label']} ({col_label}) by Municipality"
    values = df[col].dropna()
    min_val = values.min()
    max_val = values.max()
    
    step = (max_val - min_val) / 4
    colors = [factor['colorscale'][i][1] for i in [0, 1, 2, 3, 4]]
    
    legend_items = []
    for i, color in enumerate(colors):
        val = min_val + (step * i)
        legend_items.append(
            html.Div([
                html.Div(style={
                    'width': '16px',
                    'height': '16px',
                    'borderRadius': '4px',
                    'backgroundColor': color,
                    'border': '1px solid rgba(0,0,0,0.08)',
                    'boxShadow': '0 1px 2px rgba(0,0,0,0.04)'
                }),
                html.Span(format_value(val, factor['format']), style={
                    'fontSize': '11px',
                    'color': '#64748B',
                    'fontFamily': 'Space Mono, monospace'
                })
            ], className="legend-item")
        )
    
    legend = html.Div(legend_items)
    
    # Quick stats
    stats = regression_data['summary']['correlations']
    factor_stats = [s for s in stats if s['factor'] == factor_key]
    
    quick_stats = []
    for s in factor_stats[:3]:
        r = s['r']
        abs_r = abs(r)
        
        # Determine correlation strength label
        if abs_r >= 0.7:
            strength_label = "Very Strong"
            badge_style = {'background': '#D1FAE5', 'color': '#059669'}
        elif abs_r >= 0.5:
            strength_label = "Strong"
            badge_style = {'background': '#D1FAE5', 'color': '#059669'}
        elif abs_r >= 0.3:
            strength_label = "Moderate"
            badge_style = {'background': '#FEF3C7', 'color': '#D97706'}
        elif abs_r >= 0.1:
            strength_label = "Weak"
            badge_style = {'background': '#FEE2E2', 'color': '#DC2626'}
        else:
            strength_label = "Negligible"
            badge_style = {'background': '#F1F5F9', 'color': '#64748B'}
        
        quick_stats.append(
            html.Div([
                html.Div([
                    html.Span(s['outcome_label'], style={
                        'fontSize': '12px',
                        'color': '#475569',
                        'flex': '1'
                    }),
                    html.Div([
                        html.Span(strength_label, style={
                            'fontSize': '11px',
                            'fontWeight': '600',
                            'fontFamily': 'DM Sans, sans-serif',
                            'padding': '3px 10px',
                            'borderRadius': '6px',
                            **badge_style
                        })
                    ], style={'display': 'flex', 'alignItems': 'center'})
                ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center'})
            ], style={'marginBottom': '12px'})
        )
    
    # Insight card - Enhanced Key Finding
    significant_corrs = [s for s in factor_stats if s['significant']]
    if significant_corrs:
        strongest = max(significant_corrs, key=lambda x: abs(x['r']))
        direction = "higher" if strongest['r'] > 0 else "lower"
        insight_text = f"Municipalities with higher {factor['short_label'].lower()} tend to have {direction} {strongest['outcome_label'].lower()}."
        correlation_strength = "Strong" if abs(strongest['r']) >= 0.5 else "Moderate" if abs(strongest['r']) >= 0.3 else "Weak"
        insight_detail = f"Correlation strength: {correlation_strength} (r = {strongest['r']:.2f})"
        has_finding = True
    else:
        insight_text = f"No statistically significant correlations found between {factor['short_label'].lower()} and education outcomes."
        insight_detail = "Further analysis with more data points may reveal relationships."
        has_finding = False
    
    insight = html.Div([
        # Prominent header
        html.Div([
            html.Div([
                html.Div(style={
                    'width': '10px',
                    'height': '10px',
                    'borderRadius': '50%',
                    'background': 'linear-gradient(135deg, #2DD4BF 0%, #10B981 100%)',
                    'marginRight': '12px'
                }),
                html.Span("Key Finding", style={
                    'fontSize': '11px',
                    'fontWeight': '700',
                    'color': '#FFFFFF',
                    'textTransform': 'uppercase',
                    'letterSpacing': '1.2px'
                })
            ], style={'display': 'flex', 'alignItems': 'center'})
        ], style={
            'background': 'linear-gradient(135deg, #0F2942 0%, #1A3D5C 100%)',
            'padding': '12px 16px',
            'borderRadius': '10px 10px 0 0',
            'marginBottom': '0'
        }),
        
        # Content area
        html.Div([
            html.P(insight_text, style={
                'fontSize': '14px',
                'fontWeight': '500',
                'color': '#1E293B',
                'margin': '0 0 10px 0',
                'lineHeight': '1.55'
            }),
            html.Div([
                html.Span(insight_detail, style={
                    'fontSize': '12px',
                    'color': '#059669' if has_finding else '#64748B',
                    'fontFamily': 'Space Mono, monospace'
                })
            ], style={
                'padding': '10px 14px',
                'background': '#D1FAE5' if has_finding else '#F1F5F9',
                'borderRadius': '6px',
                'marginTop': '10px',
                'borderLeft': f"4px solid {'#10B981' if has_finding else '#94A3B8'}"
            })
        ], style={
            'padding': '18px',
            'background': '#FFFFFF',
            'borderRadius': '0 0 10px 10px',
            'border': '1px solid #E2E8F0',
            'borderTop': 'none'
        })
    ], className="insight-card-enhanced", style={
        'boxShadow': '0 6px 16px rgba(15, 41, 66, 0.12)',
        'borderRadius': '10px',
        'overflow': 'hidden'
    })
    
    return fig, map_title, legend, quick_stats, insight

@app.callback(
    [Output('scatter-plot', 'figure'),
     Output('stats-cards', 'children')],
    [Input('factor-tabs', 'data'),
     Input('outcome-selector', 'data')]
)
def update_scatter(factor_key, outcome_key):
    """Update scatter plot and statistics based on selections."""
    try:
        if not factor_key:
            factor_key = 'median_income'
        if not outcome_key:
            outcome_key = 'grade3_performance'
        factor = FACTORS[factor_key]
        outcome = OUTCOMES[outcome_key]
        
        fig = create_scatter_plot(factor_key, outcome_key)
        stats = get_correlation_stats(factor_key, outcome_key)
        
        r = stats.get('pearson_r', 0) if stats else 0
        p = stats.get('pearson_p', 1) if stats else 1
        r_sq = stats.get('r_squared', 0) if stats else 0
        n = stats.get('n', 0) if stats else 0
        sig = stats.get('significance_level', '') if stats else ''
        is_sig = stats.get('is_significant', False) if stats else False
        
        # Correlation description
        if abs(r) < 0.1:
            strength = "Negligible"
        elif abs(r) < 0.3:
            strength = "Weak"
        elif abs(r) < 0.5:
            strength = "Moderate"
        elif abs(r) < 0.7:
            strength = "Strong"
        else:
            strength = "Very Strong"
        
        direction = "Positive" if r > 0 else "Negative"
        
        # Stats cards - refined styling
        label_style = {'fontSize': '10px', 'color': '#64748B', 'textTransform': 'uppercase', 'letterSpacing': '0.8px', 'fontWeight': '700', 'marginBottom': '6px'}
        value_style = {'fontSize': '15px', 'fontWeight': '600', 'color': '#1E293B', 'fontFamily': 'Space Mono, monospace'}
        card_style = {'padding': '12px 14px', 'background': '#FFFFFF', 'borderRadius': '8px', 'border': '1px solid #E2E8F0', 'minWidth': '0'}
        
        # Create significance badge without asterisks
        sig_badge = html.Span("Sig.", style={
            'fontSize': '9px',
            'fontWeight': '700',
            'color': '#FFFFFF',
            'background': 'linear-gradient(135deg, #059669 0%, #10B981 100%)',
            'padding': '3px 8px',
            'borderRadius': '4px',
            'marginLeft': '8px',
            'verticalAlign': 'middle',
            'letterSpacing': '0.5px'
        }) if is_sig else None
        
        stats_cards = html.Div([
            html.Div([
                # Correlation card
                html.Div([
                    html.Div("Correlation (r)", className="stat-label", style=label_style),
                    html.Div([
                        html.Span(f"{r:.3f}", style={**value_style, 'color': '#10B981' if r > 0 else '#EF4444'}),
                        sig_badge
                    ] if sig_badge else [
                        html.Span(f"{r:.3f}", style={**value_style, 'color': '#10B981' if r > 0 else '#EF4444'})
                    ], className="stat-value", style={'display': 'flex', 'alignItems': 'center'})
                ], className="stat-card", style=card_style),
                
                # R-squared card
                html.Div([
                    html.Div("R-Squared (R²)", className="stat-label", style=label_style),
                    html.Div(f"{r_sq:.3f}", className="stat-value", style=value_style)
                ], className="stat-card", style=card_style),
                
                # Sample size card
                html.Div([
                    html.Div("Sample Size", className="stat-label", style=label_style),
                    html.Div(f"n = {n}", className="stat-value", style=value_style)
                ], className="stat-card", style=card_style),
                
                # Significance card
                html.Div([
                    html.Div("P-Value", className="stat-label", style=label_style),
                    html.Div(
                        f"p < 0.05" if is_sig else f"p = {p:.3f}",
                        className="stat-value",
                        style={**value_style, 'fontSize': '14px', 'color': '#10B981' if is_sig else '#64748B'}
                    )
                ], className="stat-card", style=card_style)
            ], className="stats-row"),
            
            # Description
            html.Div([
                html.Span(f"{strength} {direction} Correlation", style={
                    'fontSize': '13px',
                    'fontWeight': '600',
                    'color': '#1E293B'
                }),
                html.Span(f" — {r_sq * 100:.1f}% of variance in {outcome['short_label'].lower()} is explained by {factor['short_label'].lower()}.", style={
                    'fontSize': '12px',
                    'color': '#64748B'
                })
            ], className="correlation-description", style={
                'padding': '12px 14px',
                'background': '#F8F7F4',
                'borderRadius': '8px',
                'borderLeft': f'4px solid {factor["color"]}'
            })
        ])
        
        return fig, stats_cards
    
    except Exception as e:
        # Return empty figure and error message if something fails
        import traceback
        print(f"Error in update_scatter callback: {e}")
        print(traceback.format_exc())
        
        empty_fig = go.Figure()
        empty_fig.update_layout(
            annotations=[dict(
                text=f"Error loading data",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=14, color='#64748B')
            )],
            plot_bgcolor='#FAFAF8',
            paper_bgcolor='#FFFFFF'
        )
        error_card = html.Div("Unable to load correlation statistics", style={
            'padding': '20px',
            'color': '#EF4444',
            'textAlign': 'center'
        })
        return empty_fig, error_card

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == '__main__':
    app.run_server(host='0.0.0.0', port=8080, debug=False)
    

# Also add at the bottom:
application = app.server



# if __name__ == "__main__":
#     # Dash 2.x supports app.run_server; newer versions also have app.run
#     app.run(debug=True, host="127.0.0.1", port=8050)
