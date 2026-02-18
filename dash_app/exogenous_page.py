import dash
from dash import html, dash_table, dcc
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
from db.models import ExogenousFactor
from flask import current_app

def layout():
    return html.Div([
        html.H2("Exogenous Factors Analysis", style={'textAlign': 'center', 'color': '#2c3e50'}),
        
        # Filters
        html.Div([
            html.H3("Filters", style={'color': '#34495e'}),
            html.Div([
                html.Label("Expected Impact:"),
                dcc.Dropdown(
                    id='exogenous-impact-filter',
                    options=[
                        {'label': 'All Impacts', 'value': 'all'},
                        {'label': 'Positive', 'value': 'positive'},
                        {'label': 'Negative', 'value': 'negative'},
                        {'label': 'Neutral', 'value': 'neutral'}
                    ],
                    value='all',
                    style={'margin': '10px', 'width': '200px'}
                ),
                html.Label("Status:"),
                dcc.Dropdown(
                    id='exogenous-status-filter',
                    options=[
                        {'label': 'All Status', 'value': 'all'},
                        {'label': 'Active', 'value': 'active'},
                        {'label': 'Resolved', 'value': 'resolved'},
                        {'label': 'Cancelled', 'value': 'cancelled'}
                    ],
                    value='all',
                    style={'margin': '10px', 'width': '200px'}
                )
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '20px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Exogenous Factors Table
        html.Div([
            html.H3("Global Factors", style={'color': '#34495e'}),
            html.Div(id='exogenous-table-container')
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Charts
        html.Div([
            html.H3("Factor Analysis Charts", style={'color': '#34495e'}),
            html.Div([
                html.Div([
                    dcc.Graph(id='exogenous-impact-chart')
                ], style={'flex': '1'}),
                html.Div([
                    dcc.Graph(id='exogenous-status-chart')
                ], style={'flex': '1'})
            ], style={'display': 'flex', 'gap': '20px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px'})
    ])

def get_exogenous_data(impact_filter='all', status_filter='all'):
    """Get exogenous factors data from database with filters"""
    with current_app.app_context():
        query = ExogenousFactor.query
        
        if impact_filter != 'all':
            query = query.filter(ExogenousFactor.expected_impact == impact_filter)
        
        if status_filter != 'all':
            query = query.filter(ExogenousFactor.status == status_filter)
        
        factors = query.order_by(ExogenousFactor.date.desc()).all()
        
        data = []
        for record in factors:
            data.append({
                'Factor Name': record.factor_name,
                'Date': record.date.strftime('%Y-%m-%d') if record.date else "N/A",
                'Description': record.description,
                'Expected Impact': record.expected_impact,
                'Affected Currencies': record.affected_currencies,
                'Status': record.status
            })
        return data

def create_impact_chart(impact_filter='all'):
    """Create chart showing impact distribution"""
    with current_app.app_context():
        query = ExogenousFactor.query
        if impact_filter != 'all':
            query = query.filter(ExogenousFactor.expected_impact == impact_filter)
        
        factors = query.all()
        
        # Count impacts
        impacts = ['positive', 'negative', 'neutral']
        impact_counts = []
        
        for impact in impacts:
            count = sum(1 for f in factors if f.expected_impact == impact)
            impact_counts.append(count)
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=impacts,
            y=impact_counts,
            marker_color=['green', 'red', 'gray']
        ))
        
        fig.update_layout(
            title="Expected Impact Distribution",
            xaxis_title="Impact",
            yaxis_title="Number of Factors",
            height=400
        )
        
        return fig

def create_status_chart(status_filter='all'):
    """Create chart showing status distribution"""
    with current_app.app_context():
        query = ExogenousFactor.query
        if status_filter != 'all':
            query = query.filter(ExogenousFactor.status == status_filter)
        
        factors = query.all()
        
        # Count statuses
        statuses = ['active', 'resolved', 'cancelled']
        status_counts = []
        
        for status in statuses:
            count = sum(1 for f in factors if f.status == status)
            status_counts.append(count)
        
        fig = go.Figure()
        
        fig.add_trace(go.Pie(
            labels=statuses,
            values=status_counts,
            hole=0.3
        ))
        
        fig.update_layout(
            title="Factor Status Distribution",
            height=400
        )
        
        return fig

# Callbacks for interactivity
def register_callbacks(dash_app):
    @dash_app.callback(
        Output('exogenous-table-container', 'children'),
        [Input('exogenous-impact-filter', 'value'),
         Input('exogenous-status-filter', 'value')]
    )
    def update_exogenous_table(impact_filter, status_filter):
        data = get_exogenous_data(impact_filter, status_filter)
        
        if not data:
            return html.P("No data available for selected filters")
        
        return dash_table.DataTable(
            data=data,
            columns=[
                {"name": "Factor Name", "id": "Factor Name"},
                {"name": "Date", "id": "Date"},
                {"name": "Description", "id": "Description"},
                {"name": "Expected Impact", "id": "Expected Impact"},
                {"name": "Affected Currencies", "id": "Affected Currencies"},
                {"name": "Status", "id": "Status"}
            ],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'center'},
            style_header={'backgroundColor': '#34495e', 'color': 'white'},
            style_data_conditional=[
                {
                    'if': {'column_id': 'Expected Impact', 'filter_query': '{Expected Impact} = positive'},
                    'backgroundColor': '#d4edda',
                    'color': '#155724'
                },
                {
                    'if': {'column_id': 'Expected Impact', 'filter_query': '{Expected Impact} = negative'},
                    'backgroundColor': '#f8d7da',
                    'color': '#721c24'
                },
                {
                    'if': {'column_id': 'Status', 'filter_query': '{Status} = active'},
                    'backgroundColor': '#fff3cd',
                    'color': '#856404'
                },
                {
                    'if': {'column_id': 'Status', 'filter_query': '{Status} = resolved'},
                    'backgroundColor': '#d1ecf1',
                    'color': '#0c5460'
                }
            ]
        )
    
    @dash_app.callback(
        Output('exogenous-impact-chart', 'figure'),
        [Input('exogenous-impact-filter', 'value')]
    )
    def update_impact_chart(impact_filter):
        return create_impact_chart(impact_filter)
    
    @dash_app.callback(
        Output('exogenous-status-chart', 'figure'),
        [Input('exogenous-status-filter', 'value')]
    )
    def update_status_chart(status_filter):
        return create_status_chart(status_filter) 