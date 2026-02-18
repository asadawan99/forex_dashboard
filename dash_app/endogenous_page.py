import dash
from dash import html, dash_table, dcc
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
from db.models import EndogenousFactor
from flask import current_app

def layout():
    return html.Div([
        html.H2("Endogenous Factors Analysis", style={'textAlign': 'center', 'color': '#2c3e50'}),
        
        # Filters
        html.Div([
            html.H3("Filters", style={'color': '#34495e'}),
            html.Div([
                html.Label("Currency:"),
                dcc.Dropdown(
                    id='endogenous-currency-filter',
                    options=[
                        {'label': 'All Currencies', 'value': 'all'},
                        {'label': 'EUR', 'value': 'EUR'},
                        {'label': 'GBP', 'value': 'GBP'},
                        {'label': 'USD', 'value': 'USD'},
                        {'label': 'JPY', 'value': 'JPY'},
                        {'label': 'AUD', 'value': 'AUD'},
                        {'label': 'CAD', 'value': 'CAD'},
                        {'label': 'CHF', 'value': 'CHF'},
                        {'label': 'NZD', 'value': 'NZD'}
                    ],
                    value='all',
                    style={'margin': '10px', 'width': '200px'}
                ),
                html.Label("Factor Type:"),
                dcc.Dropdown(
                    id='endogenous-factor-filter',
                    options=[
                        {'label': 'All Factors', 'value': 'all'},
                        {'label': 'Policy Rate', 'value': 'policy_rate'},
                        {'label': 'Inflation', 'value': 'inflation'},
                        {'label': 'GDP Growth', 'value': 'gdp_growth'},
                        {'label': 'Unemployment', 'value': 'unemployment'},
                        {'label': 'Current Account', 'value': 'current_account'},
                        {'label': 'Fiscal Balance', 'value': 'fiscal_balance'},
                        {'label': 'PMI', 'value': 'pmi'},
                        {'label': 'PPI', 'value': 'ppi'}
                    ],
                    value='all',
                    style={'margin': '10px', 'width': '200px'}
                ),
                html.Label("Trend:"),
                dcc.Dropdown(
                    id='endogenous-trend-filter',
                    options=[
                        {'label': 'All', 'value': 'all'},
                        {'label': 'Stable', 'value': 'stable'},
                        {'label': 'Bullish', 'value': 'bullish'},
                        {'label': 'Bearish', 'value': 'bearish'}
                    ],
                    value='all',
                    style={'margin': '10px', 'width': '200px'}
                )
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '20px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Endogenous Factors Table
        html.Div([
            html.H3("Economic Factors", style={'color': '#34495e'}),
            html.Div(id='endogenous-table-container')
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Charts
        html.Div([
            html.H3("Factor Analysis Charts", style={'color': '#34495e'}),
            html.Div([
                html.Div([
                    dcc.Graph(id='endogenous-trend-chart')
                ], style={'flex': '1'}),
                html.Div([
                    dcc.Graph(id='endogenous-impact-chart')
                ], style={'flex': '1'})
            ], style={'display': 'flex', 'gap': '20px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px'})
    ])

def get_endogenous_data(currency_filter='all', factor_filter='all', trend_filter='all'):
    """Get endogenous factors data from database with filters"""
    with current_app.app_context():
        query = EndogenousFactor.query
        
        if currency_filter != 'all':
            query = query.filter(EndogenousFactor.currency == currency_filter)
        
        if factor_filter != 'all':
            query = query.filter(EndogenousFactor.factor_type == factor_filter)
        
        if trend_filter != 'all':
            query = query.filter(EndogenousFactor.trend == trend_filter)
        
        factors = query.order_by(EndogenousFactor.date.desc()).all()
        
        data = []
        for record in factors:
            data.append({
                'Currency': record.currency,
                'Factor Type': record.factor_type.replace('_', ' ').title(),
                'Date': record.date.strftime('%Y-%m-%d') if record.date else "N/A",
                'Current Value': f"{record.value:.2f}" if record.value else "N/A",
                'Previous Value': f"{record.previous_value:.2f}" if record.previous_value else "N/A",
                'Change': f"{record.value - record.previous_value:.2f}" if record.value and record.previous_value else "N/A",
                'Trend': record.trend,
                'Impact': record.impact
            })
        return data

def create_trend_chart(currency_filter='all'):
    """Create chart showing trend distribution by currency"""
    with current_app.app_context():
        query = EndogenousFactor.query
        if currency_filter != 'all':
            query = query.filter(EndogenousFactor.currency == currency_filter)
        
        factors = query.all()
        
        # Group by currency and count trends
        currencies = list(set([f.currency for f in factors]))
        trends = ['stable', 'bullish', 'bearish']
        
        fig = go.Figure()
        
        for trend in trends:
            trend_counts = []
            for currency in currencies:
                count = sum(1 for f in factors if f.currency == currency and f.trend == trend)
                trend_counts.append(count)
            
            fig.add_trace(go.Bar(
                name=trend.capitalize(),
                x=currencies,
                y=trend_counts
            ))
        
        fig.update_layout(
            title="Trend Distribution by Currency",
            xaxis_title="Currency",
            yaxis_title="Number of Factors",
            barmode='group',
            height=400
        )
        
        return fig

def create_impact_chart(currency_filter='all'):
    """Create chart showing impact distribution"""
    with current_app.app_context():
        query = EndogenousFactor.query
        if currency_filter != 'all':
            query = query.filter(EndogenousFactor.currency == currency_filter)
        
        factors = query.all()
        
        # Count impacts
        impacts = ['positive', 'negative', 'neutral']
        impact_counts = []
        
        for impact in impacts:
            count = sum(1 for f in factors if f.impact == impact)
            impact_counts.append(count)
        
        fig = go.Figure()
        
        fig.add_trace(go.Pie(
            labels=impacts,
            values=impact_counts,
            hole=0.3
        ))
        
        fig.update_layout(
            title="Impact Distribution",
            height=400
        )
        
        return fig

# Callbacks for interactivity
def register_callbacks(dash_app):
    @dash_app.callback(
        Output('endogenous-table-container', 'children'),
        [Input('endogenous-currency-filter', 'value'),
         Input('endogenous-factor-filter', 'value'),
         Input('endogenous-trend-filter', 'value')]
    )
    def update_endogenous_table(currency_filter, factor_filter, trend_filter):
        data = get_endogenous_data(currency_filter, factor_filter, trend_filter)
        
        if not data:
            return html.P("No data available for selected filters")
        
        return dash_table.DataTable(
            data=data,
            columns=[
                {"name": "Currency", "id": "Currency"},
                {"name": "Factor Type", "id": "Factor Type"},
                {"name": "Date", "id": "Date"},
                {"name": "Current Value", "id": "Current Value"},
                {"name": "Previous Value", "id": "Previous Value"},
                {"name": "Change", "id": "Change"},
                {"name": "Trend", "id": "Trend"},
                {"name": "Impact", "id": "Impact"}
            ],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'center'},
            style_header={'backgroundColor': '#34495e', 'color': 'white'},
            style_data_conditional=[
                {
                    'if': {'column_id': 'Trend', 'filter_query': '{Trend} = bullish'},
                    'backgroundColor': '#d4edda',
                    'color': '#155724'
                },
                {
                    'if': {'column_id': 'Trend', 'filter_query': '{Trend} = bearish'},
                    'backgroundColor': '#f8d7da',
                    'color': '#721c24'
                },
                {
                    'if': {'column_id': 'Impact', 'filter_query': '{Impact} = positive'},
                    'backgroundColor': '#d1ecf1',
                    'color': '#0c5460'
                },
                {
                    'if': {'column_id': 'Impact', 'filter_query': '{Impact} = negative'},
                    'backgroundColor': '#f8d7da',
                    'color': '#721c24'
                }
            ]
        )
    
    @dash_app.callback(
        Output('endogenous-trend-chart', 'figure'),
        [Input('endogenous-currency-filter', 'value')]
    )
    def update_trend_chart(currency_filter):
        return create_trend_chart(currency_filter)
    
    @dash_app.callback(
        Output('endogenous-impact-chart', 'figure'),
        [Input('endogenous-currency-filter', 'value')]
    )
    def update_impact_chart(currency_filter):
        return create_impact_chart(currency_filter) 