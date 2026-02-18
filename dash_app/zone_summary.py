import dash
from dash import html, dash_table, dcc
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
from db.models import Zone, Setting
from flask import current_app

def layout():
    return html.Div([
        html.H2("Zone Summary", style={'textAlign': 'center', 'color': '#2c3e50'}),
        
        # Risk Management Section
        html.Div([
            html.H3("Risk Management", style={'color': '#34495e'}),
            html.Div([
                html.Label("Risk Amount ($):"),
                dcc.Input(
                    id='risk-amount',
                    type='number',
                    value=1000,
                    style={'margin': '10px', 'padding': '5px'}
                ),
                html.Label("Risk-Reward Ratio:"),
                dcc.Dropdown(
                    id='rr-ratio',
                    options=[
                        {'label': '1:1', 'value': '1:1'},
                        {'label': '1:2', 'value': '1:2'},
                        {'label': '1:3', 'value': '1:3'},
                    ],
                    value='1:1',
                    style={'margin': '10px', 'width': '200px'}
                )
            ], style={'display': 'flex', 'alignItems': 'center', 'marginBottom': '20px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Zone Table
        html.Div([
            html.H3("Supply & Demand Zones", style={'color': '#34495e'}),
            html.Div(id='zone-table-container')
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px', 'marginBottom': '20px'}),
        
        # Zone Chart
        html.Div([
            html.H3("Zone Visualization", style={'color': '#34495e'}),
            dcc.Graph(id='zone-chart')
        ], style={'backgroundColor': '#f8f9fa', 'padding': '15px', 'borderRadius': '5px'})
    ])

def get_zone_data():
    """Get zone data from database"""
    with current_app.app_context():
        zones = Zone.query.all()
        data = []
        for zone in zones:
            data.append({
                'Pair': zone.pair,
                'Type': zone.type,
                'Low': f"{zone.low:.4f}",
                'High': f"{zone.high:.4f}",
                'SL': f"{zone.sl:.4f}" if zone.sl else "N/A",
                'TP': f"{zone.tp:.4f}" if zone.tp else "N/A",
                'Created': zone.created.strftime('%Y-%m-%d') if zone.created else "N/A"
            })
        return data

def calculate_position_size(risk_amount, entry_price, sl_price, rr_ratio):
    """Calculate position size based on risk management parameters"""
    if not entry_price or not sl_price:
        return 0
    
    risk_per_pip = abs(entry_price - sl_price)
    if risk_per_pip == 0:
        return 0
    
    # Calculate position size based on risk amount
    position_size = risk_amount / risk_per_pip
    
    # Apply risk-reward ratio to TP
    if rr_ratio == '1:1':
        tp_distance = risk_per_pip
    elif rr_ratio == '1:2':
        tp_distance = risk_per_pip * 2
    elif rr_ratio == '1:3':
        tp_distance = risk_per_pip * 3
    else:
        tp_distance = risk_per_pip
    
    return round(position_size, 2)

def create_zone_chart():
    """Create a chart showing zones"""
    with current_app.app_context():
        zones = Zone.query.all()
        
        # Create candlestick-like visualization for zones
        fig = go.Figure()
        
        for zone in zones:
            color = 'red' if zone.type == 'Supply' else 'green'
            fig.add_trace(go.Scatter(
                x=[zone.pair, zone.pair],
                y=[zone.low, zone.high],
                mode='lines+markers',
                name=f"{zone.pair} {zone.type}",
                line=dict(color=color, width=3),
                marker=dict(size=8)
            ))
        
        fig.update_layout(
            title="Supply & Demand Zones by Pair",
            xaxis_title="Currency Pair",
            yaxis_title="Price Level",
            height=400
        )
        
        return fig

# Callbacks for interactivity
def register_callbacks(dash_app):
    @dash_app.callback(
        Output('zone-table-container', 'children'),
        [Input('risk-amount', 'value'),
         Input('rr-ratio', 'value')]
    )
    def update_zone_table(risk_amount, rr_ratio):
        if not risk_amount:
            risk_amount = 1000
        
        data = get_zone_data()
        
        # Add position sizing calculations
        for row in data:
            try:
                entry_price = float(row['High']) if row['Type'] == 'Supply' else float(row['Low'])
                sl_price = float(row['SL']) if row['SL'] != 'N/A' else None
                
                if sl_price:
                    position_size = calculate_position_size(risk_amount, entry_price, sl_price, rr_ratio)
                    row['Position Size'] = f"{position_size:.2f}"
                else:
                    row['Position Size'] = "N/A"
            except:
                row['Position Size'] = "N/A"
        
        return dash_table.DataTable(
            data=data,
            columns=[
                {"name": "Pair", "id": "Pair"},
                {"name": "Type", "id": "Type"},
                {"name": "Low", "id": "Low"},
                {"name": "High", "id": "High"},
                {"name": "SL", "id": "SL"},
                {"name": "TP", "id": "TP"},
                {"name": "Position Size", "id": "Position Size"},
                {"name": "Created", "id": "Created"}
            ],
            style_table={'overflowX': 'auto'},
            style_cell={'textAlign': 'center'},
            style_header={'backgroundColor': '#34495e', 'color': 'white'},
            style_data_conditional=[
                {
                    'if': {'column_id': 'Type', 'filter_query': '{Type} = Supply'},
                    'backgroundColor': '#ffebee',
                    'color': '#c62828'
                },
                {
                    'if': {'column_id': 'Type', 'filter_query': '{Type} = Demand'},
                    'backgroundColor': '#e8f5e8',
                    'color': '#2e7d32'
                }
            ]
        )
    
    @dash_app.callback(
        Output('zone-chart', 'figure'),
        [Input('risk-amount', 'value')]
    )
    def update_zone_chart(risk_amount):
        return create_zone_chart() 