import dash
from dash import html, dash_table, dcc, callback_context
from dash.dependencies import Input, Output
import pandas as pd
import plotly.graph_objs as go
import plotly.express as px
from datetime import datetime, timedelta
import random

def layout():
    return html.Div([
        html.H2("Investogenie Pulse", style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '30px'}),
        
        # Controls Section
        html.Div([
            html.H3("Controls", style={'color': '#34495e', 'marginBottom': '15px'}),
            html.Div([
                html.Div([
                    html.Label("Timeframe:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
                    dcc.Dropdown(
                        id='investogenie-timeframe-filter',
                        options=[
                            {'label': '1 Hour', 'value': '1h'},
                            {'label': '4 Hours', 'value': '4h'},
                            {'label': '1 Day', 'value': '1day'}
                        ],
                        value='4h',
                        style={'width': '200px', 'marginRight': '20px'}
                    )
                ], style={'display': 'inline-block', 'marginRight': '20px'}),
                
                html.Div([
                    html.Label("Lookback Period:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
                    dcc.Dropdown(
                        id='investogenie-lookback-filter',
                        options=[
                            {'label': '7 Days', 'value': '7d'},
                            {'label': '14 Days', 'value': '14d'},
                            {'label': '30 Days', 'value': '30d'},
                            {'label': '60 Days', 'value': '60d'},
                            {'label': '90 Days', 'value': '90d'}
                        ],
                        value='14d',
                        style={'width': '200px', 'marginRight': '20px'}
                    )
                ], style={'display': 'inline-block', 'marginRight': '20px'}),
                
                html.Div([
                    html.Button(
                        'Calculate Pulse',
                        id='investogenie-calculate-btn',
                        n_clicks=0,
                        style={
                            'backgroundColor': '#3498db',
                            'color': 'white',
                            'border': 'none',
                            'padding': '10px 20px',
                            'borderRadius': '5px',
                            'cursor': 'pointer',
                            'fontSize': '14px'
                        }
                    )
                ], style={'display': 'inline-block', 'verticalAlign': 'bottom'})
            ], style={'display': 'flex', 'alignItems': 'center', 'flexWrap': 'wrap', 'gap': '10px'})
        ], style={'backgroundColor': '#f8f9fa', 'padding': '20px', 'borderRadius': '8px', 'marginBottom': '30px'}),
        
        # Results Section
        html.Div([
            html.H3("Pulse Analysis Results", style={'color': '#34495e', 'marginBottom': '20px'}),
            
            # Pulse Chart
            html.Div([
                html.H4("Pulse Chart", style={'color': '#2c3e50', 'marginBottom': '15px'}),
                dcc.Graph(
                    id='investogenie-pulse-chart',
                    style={'height': '400px'}
                )
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 'marginBottom': '20px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'}),
            
            # Pulse Scores Table
            html.Div([
                html.H4("Pulse Scores", style={'color': '#2c3e50', 'marginBottom': '15px'}),
                html.Div(id='investogenie-scores-table-container')
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'})
        ])
    ])

def generate_dummy_pulse_data(timeframe='4h', lookback='14d'):
    """Generate dummy pulse data for demonstration"""
    # Major forex pairs
    pairs = ['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD']
    
    data = []
    for pair in pairs:
        # Generate random pulse score between 0 and 100
        score = round(random.uniform(20, 95), 2)
        
        # Determine direction based on score
        if score > 70:
            direction = 'Strong Up'
        elif score > 50:
            direction = 'Up'
        elif score > 30:
            direction = 'Down'
        else:
            direction = 'Strong Down'
        
        data.append({
            'Currency Pair': pair,
            'Score': score,
            'Direction': direction,
            'Timeframe': timeframe,
            'Lookback': lookback,
            'Last Updated': datetime.now().strftime('%Y-%m-%d %H:%M')
        })
    
    # Sort by score descending
    data.sort(key=lambda x: x['Score'], reverse=True)
    return data

def create_pulse_chart(data):
    """Create pulse chart from data"""
    if not data:
        return go.Figure()
    
    pairs = [item['Currency Pair'] for item in data]
    scores = [item['Score'] for item in data]
    directions = [item['Direction'] for item in data]
    
    # Color mapping based on direction
    colors = []
    for direction in directions:
        if 'Strong Up' in direction:
            colors.append('#27ae60')  # Dark green
        elif 'Up' in direction:
            colors.append('#2ecc71')  # Light green
        elif 'Down' in direction:
            colors.append('#e74c3c')  # Light red
        else:
            colors.append('#c0392b')  # Dark red
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=pairs,
        y=scores,
        marker_color=colors,
        text=[f"{score:.1f}" for score in scores],
        textposition='auto',
        hovertemplate='<b>%{x}</b><br>Score: %{y:.1f}<br>Direction: %{customdata}<extra></extra>',
        customdata=directions
    ))
    
    fig.update_layout(
        title={
            'text': f"Investogenie Pulse Scores - {data[0]['Timeframe']} ({data[0]['Lookback']})",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 16, 'color': '#2c3e50'}
        },
        xaxis_title="Currency Pair",
        yaxis_title="Pulse Score",
        yaxis=dict(range=[0, 100]),
        height=400,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#2c3e50'),
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    return fig

def create_scores_table(data):
    """Create scores table from data"""
    if not data:
        return html.P("No data available. Click 'Calculate Pulse' to generate data.")
    
    return dash_table.DataTable(
        data=data,
        columns=[
            {"name": "Currency Pair", "id": "Currency Pair", "type": "text"},
            {"name": "Score", "id": "Score", "type": "numeric", "format": {"specifier": ".1f"}},
            {"name": "Direction", "id": "Direction", "type": "text"},
            {"name": "Timeframe", "id": "Timeframe", "type": "text"},
            {"name": "Lookback", "id": "Lookback", "type": "text"},
            {"name": "Last Updated", "id": "Last Updated", "type": "text"}
        ],
        style_table={
            'overflowX': 'auto',
            'borderRadius': '8px',
            'overflow': 'hidden'
        },
        style_header={
            'backgroundColor': '#34495e',
            'color': 'white',
            'fontWeight': 'bold',
            'textAlign': 'center'
        },
        style_cell={
            'textAlign': 'center',
            'padding': '12px',
            'border': '1px solid #ddd'
        },
        style_data_conditional=[
            {
                'if': {'column_id': 'Direction', 'filter_query': '{Direction} contains "Strong Up"'},
                'backgroundColor': '#d5f4e6',
                'color': '#27ae60',
                'fontWeight': 'bold'
            },
            {
                'if': {'column_id': 'Direction', 'filter_query': '{Direction} contains "Up"'},
                'backgroundColor': '#e8f8f5',
                'color': '#2ecc71'
            },
            {
                'if': {'column_id': 'Direction', 'filter_query': '{Direction} contains "Down"'},
                'backgroundColor': '#fdf2f2',
                'color': '#e74c3c'
            },
            {
                'if': {'column_id': 'Direction', 'filter_query': '{Direction} contains "Strong Down"'},
                'backgroundColor': '#fadbd8',
                'color': '#c0392b',
                'fontWeight': 'bold'
            }
        ],
        page_size=10,
        sort_action='native',
        sort_mode='multi'
    )

# Callbacks for interactivity
def register_callbacks(dash_app):
    @dash_app.callback(
        [Output('investogenie-pulse-chart', 'figure'),
         Output('investogenie-scores-table-container', 'children')],
        [Input('investogenie-calculate-btn', 'n_clicks')],
        [dash.State('investogenie-timeframe-filter', 'value'),
         dash.State('investogenie-lookback-filter', 'value')]
    )
    def update_investogenie_pulse(n_clicks, timeframe, lookback):
        if n_clicks == 0:
            # Initial state - return empty chart and message
            empty_fig = go.Figure()
            empty_fig.update_layout(
                title="Click 'Calculate Pulse' to generate data",
                xaxis_title="Currency Pair",
                yaxis_title="Pulse Score",
                height=400,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            return empty_fig, html.P("Click 'Calculate Pulse' to generate Investogenie Pulse data.")
        
        # Generate dummy data
        data = generate_dummy_pulse_data(timeframe, lookback)
        
        # Create chart and table
        chart = create_pulse_chart(data)
        table = create_scores_table(data)
        
        return chart, table 