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

# ============================================================================
# DATA LOADING
# ============================================================================

# Load datasets
df = pd.read_csv('data/master_dataset.csv')
with open('data/regression_complete.json', 'r') as f:
    regression_data = json.load(f)
with open('data/Municipal_Boundaries_.geojson', 'r') as f:
    geojson = json.load(f)

# ============================================================================
# CONFIGURATION
# ============================================================================

# Professional color palette
COLORS = {
    'primary': '#1E3A5F',      # Deep navy
    'secondary': '#3D5A80',    # Steel blue
    'accent': '#4A90A4',       # Teal
    'success': '#2E7D32',      # Forest green
    'warning': '#ED6C02',      # Amber
    'danger': '#C62828',       # Deep red
    'text_dark': '#212529',
    'text_muted': '#6C757D',
    'border': '#DEE2E6',
    'bg_light': '#F8F9FA',
    'white': '#FFFFFF'
}

# Factor configuration
FACTORS = {
    'median_income': {
        'column': 'median_income_avg',
        'label': 'Median Household Income',
        'short_label': 'Median Income',
        'format': '${:,.0f}',
        'color': '#1E3A5F',
        'colorscale': [[0, '#E8EEF4'], [0.25, '#B8CCE0'], [0.5, '#6B9DC4'], [0.75, '#3D5A80'], [1, '#1E3A5F']],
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
        'color': '#C62828',
        'colorscale': [[0, '#FFEBEE'], [0.25, '#FFCDD2'], [0.5, '#EF5350'], [0.75, '#D32F2F'], [1, '#C62828']],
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
        'color': '#6A1B9A',
        'colorscale': [[0, '#F3E5F5'], [0.25, '#E1BEE7'], [0.5, '#AB47BC'], [0.75, '#8E24AA'], [1, '#6A1B9A']],
        'columns': [
            {'value': 'domestic_violence_2022', 'label': '2022 Reports'}
        ]
    },
    'per_student_spending': {
        'column': 'per_student_spending_2022',
        'label': 'Per Student Spending',
        'short_label': 'Per Student Spending',
        'format': '${:,.0f}',
        'color': '#2E7D32',
        'colorscale': [[0, '#E8F5E9'], [0.25, '#C8E6C9'], [0.5, '#66BB6A'], [0.75, '#43A047'], [1, '#2E7D32']],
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
        'color': '#C62828'
    },
    'grade3_performance': {
        'column': 'grade3_performance_avg',
        'label': 'Grade 3 Performance',
        'short_label': 'Grade 3 Performance',
        'format': '{:.1%}',
        'color': '#1565C0'
    },
    'graduation_rate': {
        'column': 'graduation_rate_avg',
        'label': 'Graduation Rate',
        'short_label': 'Graduation Rate',
        'format': '{:.1%}',
        'color': '#2E7D32'
    },
    'ap_exam_score': {
        'column': 'avg_score',
        'label': 'Average AP Exam Score',
        'short_label': 'AP Exam Score',
        'format': '{:.2f}',
        'color': '#F4A261'
    }
}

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
        marker_opacity=0.85,
        marker_line_width=1,
        marker_line_color='#FFFFFF',
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>" +
            f"{factor['label']}: %{{z:,.2f}}<br>" +
            "<extra></extra>"
        ),
        customdata=df_map[['Municipality']].values,
        colorbar=dict(
            title=dict(text=factor['short_label'], font=dict(size=11, color='#212529', family='Inter, sans-serif')),
            tickfont=dict(size=10, color='#6C757D', family='Inter, sans-serif'),
            thickness=12,
            len=0.5,
            bgcolor='rgba(255,255,255,0.95)',
            bordercolor='#DEE2E6',
            borderwidth=1,
            x=1.02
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
        height=420,
        font=dict(family='Inter, sans-serif'),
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
    
    # Scatter points
    fig.add_trace(go.Scatter(
        x=x,
        y=y,
        mode='markers',
        marker=dict(
            size=9,
            color=factor['color'],
            opacity=0.75,
            line=dict(width=1, color='#FFFFFF')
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
    
    # Regression line
    reg_line = regression.get('regression_line', {})
    if reg_line:
        fig.add_trace(go.Scatter(
            x=reg_line.get('x', []),
            y=reg_line.get('y', []),
            mode='lines',
            line=dict(color=factor['color'], width=2, dash='dash'),
            hoverinfo='skip',
            name='Trend Line'
        ))
    
    r = regression.get('pearson_r', 0)
    r_sq = regression.get('r_squared', 0)
    sig = regression.get('significance_level', '')
    
    # Set y-axis tick format based on outcome type
    y_tickformat = '.0%' if is_percentage else '.2f'
    
    fig.update_layout(
        xaxis=dict(
            title=dict(text=factor['label'], font=dict(size=11, color='#212529', family='Inter, sans-serif')),
            tickfont=dict(size=10, color='#6C757D', family='Inter, sans-serif'),
            gridcolor='#E9ECEF',
            showgrid=True,
            zeroline=False,
            linecolor='#DEE2E6'
        ),
        yaxis=dict(
            title=dict(text=outcome['label'], font=dict(size=11, color='#212529', family='Inter, sans-serif')),
            tickfont=dict(size=10, color='#6C757D', family='Inter, sans-serif'),
            tickformat=y_tickformat,
            gridcolor='#E9ECEF',
            showgrid=True,
            zeroline=False,
            linecolor='#DEE2E6'
        ),
        plot_bgcolor='#FFFFFF',
        paper_bgcolor='#FFFFFF',
        margin=dict(l=50, r=15, t=30, b=50),
        height=350,
        showlegend=False,
        font=dict(family='Inter, sans-serif'),
        autosize=True,
        annotations=[
            dict(
                x=0.02,
                y=0.98,
                xref='paper',
                yref='paper',
                text=f"r = {r:.3f}{sig}<br>R² = {r_sq:.3f}",
                showarrow=False,
                font=dict(size=10, color='#212529', family='JetBrains Mono, monospace'),
                bgcolor='rgba(255,255,255,0.95)',
                bordercolor='#DEE2E6',
                borderwidth=1,
                borderpad=6,
                align='left'
            )
        ]
    )
    
    return fig

# ============================================================================
# DASH APP INITIALIZATION
# ============================================================================

app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap'
    ],
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}]
)

app.title = "Education Outcomes Project - Education Outcomes Analysis"

# ============================================================================
# LAYOUT COMPONENTS
# ============================================================================

def create_sidebar():
    """Create the sidebar navigation."""
    return html.Div([
        # Logo and title
        html.Div([
            html.Div([
                html.Div(style={
                    'width': '36px',
                    'height': '36px',
                    'background': '#1E3A5F',
                    'borderRadius': '6px',
                    'display': 'flex',
                    'alignItems': 'center',
                    'justifyContent': 'center',
                    'color': '#FFFFFF',
                    'fontSize': '14px',
                    'fontWeight': '700',
                    'fontFamily': 'Inter, sans-serif',
                    'flexShrink': '0'
                }, children="WC"),
                html.Div([
                    html.Div("Education Outcomes Project", style={
                        'fontSize': '15px',
                        'fontWeight': '600',
                        'color': '#212529',
                        'lineHeight': '1.2'
                    }),
                    html.Div("Education Analysis", style={
                        'fontSize': '11px',
                        'color': '#6C757D',
                        'lineHeight': '1.2'
                    })
                ], style={'marginLeft': '12px'})
            ], style={'display': 'flex', 'alignItems': 'center'})
        ], className="sidebar-header", style={'marginBottom': '32px', 'paddingBottom': '20px', 'borderBottom': '1px solid #E9ECEF'}),
        
        # Legend section
        html.Div([
            html.Div("MAP LEGEND", style={
                'fontSize': '10px',
                'fontWeight': '600',
                'color': '#ADB5BD',
                'textTransform': 'uppercase',
                'letterSpacing': '1px',
                'marginBottom': '12px'
            }),
            html.Div(id='legend-container')
        ], style={'marginBottom': '28px'}),
        
        # Quick stats
        html.Div([
            html.Div("CORRELATION SUMMARY", style={
                'fontSize': '10px',
                'fontWeight': '600',
                'color': '#ADB5BD',
                'textTransform': 'uppercase',
                'letterSpacing': '1px',
                'marginBottom': '12px'
            }),
            html.Div(id='quick-stats', className="quick-stats-container")
        ])
    ], className="sidebar")

def create_main_content():
    """Create the main content area."""
    return html.Div([
        # Header
        html.Div([
            html.Div([
                html.H1("Westchester County Education Analysis", style={
                    'fontSize': '22px',
                    'fontWeight': '600',
                    'color': '#212529',
                    'margin': '0',
                    'marginBottom': '4px'
                }),
                html.P("Analyzing correlations between socio-economic factors and educational outcomes", style={
                    'fontSize': '13px',
                    'color': '#6C757D',
                    'margin': '0'
                })
            ]),
        ], style={'marginBottom': '24px'}),
        
        # Factor tabs
        html.Div([
            dcc.Tabs(
                id='factor-tabs',
                value='median_income',
                className="custom-tabs",
                children=[
                    dcc.Tab(
                        label='Median Income',
                        value='median_income',
                        className="custom-tab",
                        style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid transparent',
                            'fontWeight': '500',
                            'fontSize': '13px',
                            'color': '#6C757D',
                            'backgroundColor': 'transparent',
                            'whiteSpace': 'nowrap'
                        },
                        selected_style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid #1E3A5F',
                            'fontWeight': '600',
                            'fontSize': '13px',
                            'backgroundColor': 'transparent',
                            'color': '#1E3A5F',
                            'whiteSpace': 'nowrap'
                        }
                    ),
                    dcc.Tab(
                        label='Child Poverty',
                        value='children_poverty',
                        className="custom-tab",
                        style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid transparent',
                            'fontWeight': '500',
                            'fontSize': '13px',
                            'color': '#6C757D',
                            'backgroundColor': 'transparent',
                            'whiteSpace': 'nowrap'
                        },
                        selected_style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid #C62828',
                            'fontWeight': '600',
                            'fontSize': '13px',
                            'backgroundColor': 'transparent',
                            'color': '#C62828',
                            'whiteSpace': 'nowrap'
                        }
                    ),
                    dcc.Tab(
                        label='Domestic Violence',
                        value='domestic_violence',
                        className="custom-tab",
                        style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid transparent',
                            'fontWeight': '500',
                            'fontSize': '13px',
                            'color': '#6C757D',
                            'backgroundColor': 'transparent',
                            'whiteSpace': 'nowrap'
                        },
                        selected_style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid #6A1B9A',
                            'fontWeight': '600',
                            'fontSize': '13px',
                            'backgroundColor': 'transparent',
                            'color': '#6A1B9A',
                            'whiteSpace': 'nowrap'
                        }
                    ),
                    dcc.Tab(
                        label='Per Student Spending',
                        value='per_student_spending',
                        className="custom-tab",
                        style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid transparent',
                            'fontWeight': '500',
                            'fontSize': '13px',
                            'color': '#6C757D',
                            'backgroundColor': 'transparent',
                            'whiteSpace': 'nowrap'
                        },
                        selected_style={
                            'padding': '10px 16px',
                            'border': 'none',
                            'borderBottom': '2px solid #2E7D32',
                            'fontWeight': '600',
                            'fontSize': '13px',
                            'backgroundColor': 'transparent',
                            'color': '#2E7D32',
                            'whiteSpace': 'nowrap'
                        }
                    ),
                ],
                style={'borderBottom': '1px solid #DEE2E6', 'marginBottom': '24px'}
            )
        ], className="tab-parent"),
        
        # Content grid
        html.Div([
            # Left column - Map
            html.Div([
                html.Div([
                    html.Div([
                        html.Span(id='map-title', children="Median Household Income by Municipality", style={
                            'fontSize': '14px',
                            'fontWeight': '600',
                            'color': '#212529'
                        })
                    ], style={'flex': '1', 'minWidth': '0'}),
                    html.Div([
                        html.Div("View By", style={
                            'fontSize': '10px',
                            'fontWeight': '600',
                            'color': '#6C757D',
                            'textTransform': 'uppercase',
                            'letterSpacing': '0.5px',
                            'marginRight': '8px'
                        }),
                        dcc.Dropdown(
                            id='column-selector',
                            options=[
                                {'label': 'Overall Average', 'value': 'median_income_avg'}
                            ],
                            value='median_income_avg',
                            clearable=False,
                            style={
                                'width': '160px',
                                'fontSize': '12px',
                                'minWidth': '140px'
                            }
                        )
                    ], className="view-by-container", style={'display': 'flex', 'alignItems': 'center', 'flexShrink': '0'})
                ], className="section-title map-header", style={
                    'display': 'flex',
                    'justifyContent': 'space-between',
                    'alignItems': 'center',
                    'marginBottom': '14px',
                    'paddingBottom': '10px',
                    'borderBottom': '1px solid #E9ECEF',
                    'flexWrap': 'wrap',
                    'gap': '12px'
                }),
                html.Div([
                    dcc.Graph(
                        id='choropleth-map',
                        config={'displayModeBar': False, 'scrollZoom': True},
                        style={'borderRadius': '8px', 'height': '100%', 'minHeight': '350px'}
                    )
                ], className="map-container", style={'minHeight': '350px'}),
                
                # Key insight card
                html.Div(id='insight-card', style={'marginTop': '16px'})
            ], className="map-column"),
            
            # Right column - Charts
            html.Div([
                html.Div([
                    html.Span("Correlation Analysis", style={
                        'fontSize': '14px',
                        'fontWeight': '600',
                        'color': '#212529'
                    })
                ], className="section-title"),
                
                # Outcome selector
                html.Div([
                    html.Div("Education Outcome", style={
                        'fontSize': '11px',
                        'fontWeight': '600',
                        'color': '#6C757D',
                        'marginBottom': '8px',
                        'textTransform': 'uppercase',
                        'letterSpacing': '0.5px'
                    }),
                    dcc.RadioItems(
                        id='outcome-selector',
                        options=[
                            {'label': 'Grade 3 Performance', 'value': 'grade3_performance'},
                            {'label': 'Graduation Rate', 'value': 'graduation_rate'},
                            {'label': 'Suspension Rate', 'value': 'suspension_rate'},
                            {'label': 'AP Exam Score', 'value': 'ap_exam_score'},
                        ],
                        value='grade3_performance',
                        inline=True,
                        className="outcome-selector",
                        style={'display': 'flex', 'gap': '8px', 'flexWrap': 'wrap'},
                        inputStyle={'marginRight': '6px'},
                        labelStyle={
                            'display': 'flex',
                            'alignItems': 'center',
                            'padding': '8px 14px',
                            'background': '#F8F9FA',
                            'borderRadius': '6px',
                            'cursor': 'pointer',
                            'fontSize': '12px',
                            'fontWeight': '500',
                            'color': '#495057',
                            'border': '1px solid #E9ECEF'
                        }
                    )
                ], style={'marginBottom': '20px'}),
                
                # Scatter plot
                html.Div([
                    dcc.Graph(
                        id='scatter-plot',
                        config={'displayModeBar': False},
                        style={'height': '100%', 'minHeight': '300px'}
                    )
                ], className="chart-container", style={'minHeight': '300px'}),
                
                # Statistics cards
                html.Div(id='stats-cards', style={'marginTop': '16px'})
                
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
                        'color': 'rgba(255,255,255,0.8)'
                    })
                ], style={
                    'fontSize': '12px',
                    'textTransform': 'uppercase',
                    'letterSpacing': '2px',
                    'marginBottom': '16px'
                }),
                html.H1("Understanding How Socioeconomic Factors Shape Educational Outcomes", style={
                    'fontSize': '32px',
                    'fontWeight': '700',
                    'color': '#FFFFFF',
                    'margin': '0 0 20px 0',
                    'lineHeight': '1.25',
                    'maxWidth': '800px'
                }),
                html.P(
                    "Educational success is an important component in assessing a child's overall wellbeing. "
                    "In this analysis, we use available data to determine how different socioeconomic factors "
                    "impact a child's educational success across Westchester County municipalities.",
                    style={
                        'fontSize': '16px',
                        'color': 'rgba(255,255,255,0.85)',
                        'margin': '0',
                        'lineHeight': '1.6',
                        'maxWidth': '650px'
                    }
                )
            ], style={'maxWidth': '900px'})
        ], className="hero-content")
    ], className="hero-section")

def create_sources():
    """Create the data sources footer section."""
    return html.Div([
        html.Div([
            html.Div([
                html.Div("Data Sources", style={
                    'fontSize': '11px',
                    'fontWeight': '600',
                    'color': '#6C757D',
                    'textTransform': 'uppercase',
                    'letterSpacing': '1px',
                    'marginBottom': '12px'
                }),
                html.Div([
                    html.Div([
                        html.Div(style={
                            'width': '6px',
                            'height': '6px',
                            'borderRadius': '50%',
                            'background': '#1E3A5F',
                            'marginTop': '6px',
                            'flexShrink': '0'
                        }),
                        html.Span("New York State Education Department", style={
                            'fontSize': '13px',
                            'color': '#495057'
                        })
                    ], className="source-item"),
                    html.Div([
                        html.Div(style={
                            'width': '6px',
                            'height': '6px',
                            'borderRadius': '50%',
                            'background': '#2E7D32',
                            'marginTop': '6px',
                            'flexShrink': '0'
                        }),
                        html.Span("U.S. Census Bureau", style={
                            'fontSize': '13px',
                            'color': '#495057'
                        })
                    ], className="source-item"),
                    html.Div([
                        html.Div(style={
                            'width': '6px',
                            'height': '6px',
                            'borderRadius': '50%',
                            'background': '#6A1B9A',
                            'marginTop': '6px',
                            'flexShrink': '0'
                        }),
                        html.Span("New York State Division of Criminal Justice Services", style={
                            'fontSize': '13px',
                            'color': '#495057'
                        })
                    ], className="source-item")
                ], className="sources-list")
            ], style={'flex': '1'}),
            html.Div([
                html.Div("© 2026 Education Outcomes Project", style={
                    'fontSize': '12px',
                    'color': '#6C757D'
                }),
                html.Div("Westchester County Education Analysis", style={
                    'fontSize': '11px',
                    'color': '#ADB5BD',
                    'marginTop': '4px'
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
    [Output('column-selector', 'options'),
     Output('column-selector', 'value')],
    [Input('factor-tabs', 'value')]
)
def update_column_options(factor_key):
    """Update column selector options when factor changes."""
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
    [Input('factor-tabs', 'value'),
     Input('column-selector', 'value')]
)
def update_map(factor_key, selected_column):
    """Update the choropleth map and sidebar based on selected factor."""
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
                    'width': '14px',
                    'height': '14px',
                    'borderRadius': '3px',
                    'backgroundColor': color,
                    'border': '1px solid rgba(0,0,0,0.1)'
                }),
                html.Span(format_value(val, factor['format']), style={
                    'fontSize': '11px',
                    'color': '#6C757D',
                    'fontFamily': 'JetBrains Mono, monospace'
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
        if r > 0.1:
            badge_style = {'background': '#E8F5E9', 'color': '#2E7D32'}
        elif r < -0.1:
            badge_style = {'background': '#FFEBEE', 'color': '#C62828'}
        else:
            badge_style = {'background': '#F5F5F5', 'color': '#757575'}
        
        quick_stats.append(
            html.Div([
                html.Div([
                    html.Span(s['outcome_label'], style={
                        'fontSize': '11px',
                        'color': '#6C757D',
                        'flex': '1'
                    }),
                    html.Span(f"r = {r:.2f}{s['significance_level']}", style={
                        'fontSize': '10px',
                        'fontWeight': '600',
                        'fontFamily': 'JetBrains Mono, monospace',
                        'padding': '2px 8px',
                        'borderRadius': '4px',
                        **badge_style
                    })
                ], style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'center'})
            ], style={'marginBottom': '10px'})
        )
    
    # Insight card
    significant_corrs = [s for s in factor_stats if s['significant']]
    if significant_corrs:
        strongest = max(significant_corrs, key=lambda x: abs(x['r']))
        direction = "higher" if strongest['r'] > 0 else "lower"
        insight_text = f"Municipalities with higher {factor['short_label'].lower()} tend to have {direction} {strongest['outcome_label'].lower()}."
    else:
        insight_text = f"No statistically significant correlations found between {factor['short_label'].lower()} and education outcomes."
    
    insight = html.Div([
        html.Div([
            html.Span("Key Finding", style={
                'fontWeight': '600',
                'color': '#1E3A5F',
                'fontSize': '12px'
            })
        ], style={'marginBottom': '8px'}),
        html.P(insight_text, style={
            'fontSize': '12px',
            'color': '#495057',
            'margin': '0',
            'lineHeight': '1.5'
        })
    ], className="insight-card")
    
    return fig, map_title, legend, quick_stats, insight

@app.callback(
    [Output('scatter-plot', 'figure'),
     Output('stats-cards', 'children')],
    [Input('factor-tabs', 'value'),
     Input('outcome-selector', 'value')]
)
def update_scatter(factor_key, outcome_key):
    """Update scatter plot and statistics based on selections."""
    factor = FACTORS[factor_key]
    outcome = OUTCOMES[outcome_key]
    
    fig = create_scatter_plot(factor_key, outcome_key)
    stats = get_correlation_stats(factor_key, outcome_key)
    
    r = stats.get('pearson_r', 0)
    p = stats.get('pearson_p', 1)
    r_sq = stats.get('r_squared', 0)
    n = stats.get('n', 0)
    sig = stats.get('significance_level', '')
    is_sig = stats.get('is_significant', False)
    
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
    
    # Stats cards - smaller font sizes
    label_style = {'fontSize': '9px', 'color': '#6C757D', 'textTransform': 'uppercase', 'letterSpacing': '0.5px', 'fontWeight': '600', 'marginBottom': '4px'}
    value_style = {'fontSize': '14px', 'fontWeight': '600', 'color': '#212529', 'fontFamily': 'JetBrains Mono, monospace'}
    card_style = {'padding': '10px 12px', 'background': '#FFFFFF', 'borderRadius': '6px', 'border': '1px solid #E9ECEF', 'minWidth': '0'}
    
    stats_cards = html.Div([
        html.Div([
            # Correlation card
            html.Div([
                html.Div("CORRELATION (r)", className="stat-label", style=label_style),
                html.Div(f"{r:.3f}{sig}", className="stat-value", style={**value_style, 'color': '#2E7D32' if r > 0 else '#C62828'})
            ], className="stat-card", style=card_style),
            
            # R-squared card
            html.Div([
                html.Div("R-SQUARED", className="stat-label", style=label_style),
                html.Div(f"{r_sq:.3f}", className="stat-value", style=value_style)
            ], className="stat-card", style=card_style),
            
            # Sample size card
            html.Div([
                html.Div("SAMPLE SIZE", className="stat-label", style=label_style),
                html.Div(f"n = {n}", className="stat-value", style=value_style)
            ], className="stat-card", style=card_style),
            
            # Significance card
            html.Div([
                html.Div("P-VALUE", className="stat-label", style=label_style),
                html.Div(
                    f"p < 0.05" if is_sig else f"p = {p:.3f}",
                    className="stat-value",
                    style={**value_style, 'fontSize': '13px', 'color': '#2E7D32' if is_sig else '#6C757D'}
                )
            ], className="stat-card", style=card_style)
        ], className="stats-row"),
        
        # Description
        html.Div([
            html.Span(f"{strength} {direction} Correlation", style={
                'fontSize': '12px',
                'fontWeight': '600',
                'color': '#212529'
            }),
            html.Span(f" — {r_sq * 100:.1f}% of variance in {outcome['short_label'].lower()} is explained by {factor['short_label'].lower()}.", style={
                'fontSize': '11px',
                'color': '#6C757D'
            })
        ], className="correlation-description", style={
            'padding': '10px 12px',
            'background': '#F8F9FA',
            'borderRadius': '6px',
            'borderLeft': f'3px solid {factor["color"]}'
        })
    ])
    
    return fig, stats_cards

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == '__main__':
    app.run_server(host='0.0.0.0', port=8080, debug=False)

# Also add at the bottom:
application = app.server
