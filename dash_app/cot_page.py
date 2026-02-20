import dash
from dash import html, dash_table, dcc
from dash.dependencies import Input, Output, State
import pandas as pd
import plotly.graph_objs as go
from db.models import db
from flask import current_app
from datetime import timedelta
from dash.dash_table.Format import Format, Scheme, Sign, Symbol
import traceback

def layout():
    # Static list of currencies for dropdown
    currencies = ['EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD', 
                  'BTC', 'ETH', 'SP500', 'NAS100', 'USD', 'GOLD', 'SILVER']

    return html.Div([
        html.H2("Commitment of Traders (COT) Analysis", style={'textAlign': 'center', 'color': '#ecf0f1', 'padding': '20px'}),
        
        # Debug Output (Hidden/Visible for testing)
        html.Div(id='cot-debug-output', style={'color': 'yellow', 'textAlign': 'center', 'marginBottom': '10px'}),

        # Main Navigation
        html.Div([
            dcc.Tabs(id='cot-view-tabs', value='summary', children=[
                dcc.Tab(label='Weekly Summary (All Assets)', value='summary', style={'fontWeight': 'bold'}, selected_style={'backgroundColor': '#2c3e50', 'color': 'white'}),
                dcc.Tab(label='Historical Detail (Single Asset)', value='historical', style={'fontWeight': 'bold'}, selected_style={'backgroundColor': '#2c3e50', 'color': 'white'}),
                dcc.Tab(label='Pro Dashboard', value='pro', style={'fontWeight': 'bold', 'color': '#f1c40f'}, selected_style={'backgroundColor': '#f1c40f', 'color': 'black'}),
            ], style={'marginBottom': '20px'}),
            
            # Filters Container
            html.Div([
                # Summary Filters
                html.Div(id='summary-filters-container', children=[
                    html.Label("Filter Trader Types:", style={'marginRight': '10px', 'fontWeight': 'bold'}),
                    dcc.RadioItems(
                        id='cot-trader-filter',
                        options=[
                            {'label': ' All Types', 'value': 'all'},
                            {'label': ' Non-Commercial', 'value': 'non-comm'},
                            {'label': ' Commercial', 'value': 'comm'},
                            {'label': ' Non-Reportable', 'value': 'non-rep'}
                        ],
                        value='all',
                        labelStyle={'display': 'inline-block', 'marginRight': '15px'},
                        inputStyle={'marginRight': '5px'}
                    )
                ], style={'display': 'block'}), # Default visible
                
                # Historical Filters
                html.Div(id='historical-filters-container', children=[
                    html.Label("Select Asset:", style={'marginRight': '10px', 'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='cot-currency-select',
                        options=[{'label': c, 'value': c} for c in currencies],
                        value='EUR',
                        style={'width': '200px', 'color': 'black'}
                    )
                ], style={'display': 'none'}), # Default hidden
                
                # Refresh Section (Right Aligned)
                html.Div([
                    html.Button("↻ Refresh Asset", id='cot-refresh-btn', n_clicks=0, 
                                style={'backgroundColor': '#e67e22', 'color': 'white', 'border': 'none', 'padding': '8px 15px', 'borderRadius': '5px', 'cursor': 'pointer', 'fontWeight': 'bold'}),
                    html.Div(id='cot-refresh-status', style={'marginLeft': '10px', 'fontSize': '0.9em', 'color': '#f39c12'})
                ], style={'marginLeft': 'auto', 'display': 'flex', 'alignItems': 'center'})
                
            ], style={'padding': '15px', 'backgroundColor': '#34495e', 'borderRadius': '8px', 'marginBottom': '20px', 'color': 'white', 'display': 'flex', 'alignItems': 'center'})
        ]),
        
        # --- Standard View Container (Summary & Historical) ---
        html.Div(id='cot-standard-view', children=[
            # Data Table
            html.Div([
            dash_table.DataTable(
                id='cot-data-table',
                style_table={'overflowX': 'auto'},
                style_header={
                    'backgroundColor': '#2c3e50',
                    'color': 'white',
                    'fontWeight': 'bold',
                    'textAlign': 'center'
                },
                style_cell={
                    'backgroundColor': '#2c3e50',
                    'color': '#ecf0f1',
                    'border': '1px solid #7f8c8d',
                    'textAlign': 'center',
                    'minWidth': '80px', 'width': '100px', 'maxWidth': '150px'
                },
                style_data_conditional=[
                    # Positive/Negative Text Colors for Changes
                    {
                        'if': {'filter_query': '{Net NC Change} > 0', 'column_id': 'Net NC Change'},
                        'color': '#2ecc71', 'fontWeight': 'bold'
                    },
                    {
                        'if': {'filter_query': '{Net NC Change} < 0', 'column_id': 'Net NC Change'},
                        'color': '#e74c3c', 'fontWeight': 'bold'
                    },
                     {
                        'if': {'filter_query': '{Net Comm Change} > 0', 'column_id': 'Net Comm Change'},
                        'color': '#2ecc71', 'fontWeight': 'bold'
                    },
                    {
                        'if': {'filter_query': '{Net Comm Change} < 0', 'column_id': 'Net Comm Change'},
                        'color': '#e74c3c', 'fontWeight': 'bold'
                    },
                    {
                        'if': {'filter_query': '{Flip Signal} = "Bullish Flip"', 'column_id': 'Flip Signal'},
                        'backgroundColor': '#1e8449', 'color': 'white', 'fontWeight': 'bold'
                    },
                    {
                        'if': {'filter_query': '{Flip Signal} = "Bearish Flip"', 'column_id': 'Flip Signal'},
                        'backgroundColor': '#c0392b', 'color': 'white', 'fontWeight': 'bold'
                    }
                ],
                sort_action="native",
                sort_mode="multi",
                page_action="native",
                page_current=0,
                page_size=20,
            )
        ], style={'marginBottom': '30px'}),
        
        # Charts Section
        html.Div([
            html.H3("Analysis Charts", style={'color': '#ecf0f1'}),
            
            # Row 1: Net Positions & Index
            html.Div([
                dcc.Graph(id='cot-positions-chart', style={'height': '400px'}),
                dcc.Graph(id='cot-index-chart', style={'height': '400px'})
            ], style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr', 'gap': '20px', 'marginBottom': '20px'}),
            
            # Row 2: Weekly Change % & Long/Short %
            html.Div([
                dcc.Graph(id='cot-net-change-pct-chart', style={'height': '400px'}),
                dcc.Graph(id='cot-long-short-pct-chart', style={'height': '400px'})
            ], style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr', 'gap': '20px'})

        ], style={'backgroundColor': '#34495e', 'padding': '20px', 'borderRadius': '8px'}),
        ]), # End standard view

        # --- Pro View Container (Market Bulls Theme) ---
        html.Div(id='cot-pro-view', style={'display': 'none'}, children=[
            
            # Top Row: Price Chart (Left) + Legacy Report Table (Right)
            html.Div([
                # Left Column: Charts
                html.Div([
                    # 1. Price Chart
                    html.Div([
                        html.H4("Price Action", style={'color': '#ecf0f1', 'marginBottom': '5px'}),
                        dcc.Graph(id='cot-pro-price-chart', style={'height': '350px'}, config={'displayModeBar': False}),
                    ], className='card-container', style={'backgroundColor': '#34495e', 'padding': '15px', 'borderRadius': '8px', 'marginBottom': '20px'}),
                    
                    # 2. Net Positions Chart
                    html.Div([
                        html.H4("Net Positions (Commercials vs Large Specs)", style={'color': '#ecf0f1', 'marginBottom': '5px'}),
                        dcc.Graph(id='cot-pro-net-chart', style={'height': '250px'}, config={'displayModeBar': False}),
                    ], className='card-container', style={'backgroundColor': '#34495e', 'padding': '15px', 'borderRadius': '8px'}),
                    
                ], style={'flex': '2', 'display': 'flex', 'flexDirection': 'column', 'marginRight': '20px'}),
                
                # Right Column: Legacy Report Matrix
                html.Div([
                    html.H4("Legacy Report Summary", style={'color': '#ecf0f1', 'marginBottom': '15px', 'textAlign': 'center'}),
                    dash_table.DataTable(
                        id='cot-pro-legacy-table',
                        columns=[
                            {'name': 'Type', 'id': 'Type'},
                            {'name': 'Long', 'id': 'Long', 'presentation': 'markdown'},
                            {'name': 'Short', 'id': 'Short', 'presentation': 'markdown'},
                            {'name': 'Spread', 'id': 'Spread', 'presentation': 'markdown'},
                            {'name': 'Net', 'id': 'Net', 'presentation': 'markdown'},
                        ],
                        style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold', 'border': '1px solid #7f8c8d'},
                        style_cell={'backgroundColor': '#34495e', 'color': '#ecf0f1', 'border': '1px solid #7f8c8d', 'textAlign': 'center', 'fontFamily': 'Segoe UI'},
                        style_data_conditional=[
                            {'if': {'filter_query': '{Type} = "Commercials"'}, 'color': '#e74c3c', 'fontWeight': 'bold'},
                            {'if': {'filter_query': '{Type} = "Non-Commercials"'}, 'color': '#2ecc71', 'fontWeight': 'bold'},
                            {'if': {'filter_query': '{Type} = "Small Traders"'}, 'color': '#f39c12', 'fontWeight': 'bold'},
                        ],
                        markdown_options={'html': True} # Enable HTML in markdown if needed, or just markdown
                    )
                ], className='card-container', style={'flex': '1', 'backgroundColor': '#34495e', 'padding': '15px', 'borderRadius': '8px', 'overflowY': 'auto'})
                
            ], style={'display': 'flex', 'flexDirection': 'row', 'marginBottom': '20px'}),
            
            # Bottom Row: Gauges (Left) + Donuts (Right)
            html.Div([
                # Gauges
                html.Div([
                    html.H4("Sentiment Gauges", style={'color': '#ecf0f1', 'marginBottom': '10px', 'textAlign': 'center'}),
                    dcc.Graph(id='cot-pro-gauges', style={'height': '300px'})
                ], className='card-container', style={'flex': '1', 'backgroundColor': '#34495e', 'padding': '15px', 'borderRadius': '8px', 'marginRight': '20px'}),
                
                # Donuts
                html.Div([
                    html.H4("Long vs Short Ratio", style={'color': '#ecf0f1', 'marginBottom': '10px', 'textAlign': 'center'}),
                    dcc.Graph(id='cot-pro-donuts', style={'height': '300px'})
                ], className='card-container', style={'flex': '1', 'backgroundColor': '#34495e', 'padding': '15px', 'borderRadius': '8px'})
                
            ], style={'display': 'flex', 'flexDirection': 'row', 'height': '350px'})
            
        ]), # End pro view
        
    ], style={'backgroundColor': '#1a252f', 'minHeight': '100vh', 'padding': '20px'})

# Callbacks
def register_callbacks(dash_app):
    
    # 1. Update Visibility of Filters AND Views based on Tab
    @dash_app.callback(
        [Output('summary-filters-container', 'style'),
         Output('historical-filters-container', 'style'),
         Output('cot-standard-view', 'style'),
         Output('cot-pro-view', 'style')],
        [Input('cot-view-tabs', 'value')]
    )
    def toggle_views(selected_tab):
        # Filters: Summary gets Summary Filters. Historical & Pro get Asset Selector.
        # Views: Summary & Historical get Standard View. Pro gets Pro View.
        
        filters_summary = {'display': 'block'} if selected_tab == 'summary' else {'display': 'none'}
        filters_asset = {'display': 'none'} if selected_tab == 'summary' else {'display': 'block'}
        
        view_standard = {'display': 'block'} if selected_tab in ['summary', 'historical'] else {'display': 'none'}
        view_pro = {'display': 'block'} if selected_tab == 'pro' else {'display': 'none'}
        
        return filters_summary, filters_asset, view_standard, view_pro

    # 2. Main Update Callback
    # --- Callbacks ---
    
    @dash_app.callback(
        [Output('cot-data-table', 'data'),
         Output('cot-data-table', 'columns'),
         Output('cot-positions-chart', 'figure'),
         Output('cot-index-chart', 'figure'),
         Output('cot-net-change-pct-chart', 'figure'),
         Output('cot-long-short-pct-chart', 'figure'),
         Output('cot-pro-price-chart', 'figure'),
         Output('cot-pro-net-chart', 'figure'),
         Output('cot-pro-legacy-table', 'data'),
         Output('cot-pro-gauges', 'figure'),
         Output('cot-pro-donuts', 'figure'),
         Output('cot-debug-output', 'children')],
        [Input('cot-view-tabs', 'value'),
         Input('cot-trader-filter', 'value'), 
         Input('cot-currency-select', 'value')] 
    )
    def update_dashboard(view_mode, trader_filter, currency_select):
        debug_msg = "Status: OK"
        
        # Default Returns (Empty)
        empty_fig = go.Figure()
        empty_data = []
        
        try:
            from db.models import ASSET_MODELS, PriceData
            
            data = []
            
            # --- FETCH DATA ---
            with current_app.app_context():
                
                # --- PRO VIEW LOGIC ---
                if view_mode == 'pro':
                    # 1. Fetch COT Data
                    ModelClass = ASSET_MODELS.get(currency_select)
                    if not ModelClass:
                        return [], [], empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_data, empty_fig, empty_fig, "Error: Asset model not found"
                    
                    # Get Latest Record for Table/Gauges
                    latest_rec = ModelClass.query.order_by(ModelClass.date.desc()).first()
                    # Get History for Chart
                    history_recs = ModelClass.query.order_by(ModelClass.date.asc()).all()
                    
                    if not latest_rec:
                         return [], [], empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_data, empty_fig, empty_fig, "Error: No data"

                    # 2. Fetch Price Data (If available)
                    # Map COT Asset to Price Pair
                    PRICE_MAP = {
                        'EUR': 'EUR/USD', 'GBP': 'GBP/USD', 'JPY': 'USD/JPY', 'CHF': 'USD/CHF',
                        'CAD': 'USD/CAD', 'AUD': 'AUD/USD', 'NZD': 'NZD/USD',
                        'BTC': 'BTC/USD', 'ETH': 'ETH/USD', 'GOLD': 'XAU/USD', 'SILVER': 'XAG/USD',
                        'SP500': 'SPX', 'NAS100': 'NDX', 'USD': 'DXY' 
                    }
                    pair = PRICE_MAP.get(currency_select)
                    price_df = pd.DataFrame()
                    if pair:
                        # Fetch Daily candles for chart
                        p_recs = PriceData.query.filter_by(pair=pair).order_by(PriceData.datetime.asc()).all()
                        if p_recs:
                            price_data = [{'date': r.datetime, 'open': r.open, 'high': r.high, 'low': r.low, 'close': r.close} for r in p_recs]
                            price_df = pd.DataFrame(price_data)

                    # --- BUILD PRO COMPONENTS ---

                    # A. Price Chart (Candlesticks)
                    fig_price = go.Figure()
                    if not price_df.empty:
                        fig_price.add_trace(go.Candlestick(
                            x=price_df['date'], open=price_df['open'], high=price_df['high'], low=price_df['low'], close=price_df['close'],
                            name='Price'
                        ))
                    fig_price.update_layout(
                        title=f"{currency_select} Price Action", 
                        template='plotly_dark', 
                        paper_bgcolor='rgba(0,0,0,0)', 
                        plot_bgcolor='rgba(0,0,0,0)', 
                        xaxis_rangeslider_visible=False,
                        margin=dict(l=40, r=40, t=40, b=40)
                    )

                    # B. Net Positions Chart
                    fig_net = go.Figure()
                    cot_dates = [r.date for r in history_recs]
                    net_nc_hist = [r.net_non_commercial for r in history_recs]
                    net_comm_hist = [r.net_commercial for r in history_recs]
                    
                    fig_net.add_trace(go.Scatter(x=cot_dates, y=net_nc_hist, name='Net Non-Comm', line=dict(color='#2ecc71', width=2)))
                    fig_net.add_trace(go.Scatter(x=cot_dates, y=net_comm_hist, name='Net Comm', line=dict(color='#e74c3c', width=2)))
                    fig_net.add_trace(go.Scatter(x=cot_dates, y=[0]*len(cot_dates), name='Zero Line', line=dict(color='gray', width=1, dash='dash'), showlegend=False))
                    
                    fig_net.update_layout(
                        title="Net Positions Trend", 
                        template='plotly_dark', 
                        paper_bgcolor='rgba(0,0,0,0)', 
                        plot_bgcolor='rgba(0,0,0,0)',
                        margin=dict(l=40, r=40, t=40, b=40),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                    )

                    # C. Legacy Report DataTable
                    rec = latest_rec
                    
                    def fmt_cell(val, chg):
                        val_str = f"**{val}**" if val is not None else "-"
                        if chg and chg != 0:
                            color = "#2ecc71" if chg > 0 else "#e74c3c"
                            sign = "+" if chg > 0 else ""
                            return f"{val_str} <span style='font-size:0.85em; color:{color}; margin-left:6px'>({sign}{chg})</span>"
                        return val_str

                    table_data = [
                        {
                            'Type': 'Commercials',
                            'Long': fmt_cell(rec.commercial_long, rec.commercial_long_change),
                            'Short': fmt_cell(rec.commercial_short, rec.commercial_short_change),
                            'Spread': '-',
                            'Net': fmt_cell(rec.net_commercial, rec.net_commercial_change)
                        },
                        {
                            'Type': 'Non-Commercials',
                            'Long': fmt_cell(rec.non_commercial_long, rec.non_commercial_long_change),
                            'Short': fmt_cell(rec.non_commercial_short, rec.non_commercial_short_change),
                            'Spread': fmt_cell(rec.non_commercial_spread, 0), # No change tracked usually
                            'Net': fmt_cell(rec.net_non_commercial, rec.net_non_commercial_change)
                        },
                        {
                            'Type': 'Small Traders',
                            'Long': fmt_cell(rec.non_reportable_long, rec.non_reportable_long_change),
                            'Short': fmt_cell(rec.non_reportable_short, rec.non_reportable_short_change),
                            'Spread': '-',
                            'Net': fmt_cell(rec.net_non_reportable, rec.net_non_reportable_change)
                        },
                        {
                            'Type': 'Open Interest',
                            'Long': f"**{rec.open_interest or 0}**", # Merged cell hack not possible in DataTable easily, so putting in Long for now, or maybe just a separate row logic?
                            # Actually, for Open Interest, it usually spans. In DataTable, I can't span.
                            # I will put it in the 'Net' column or 'Long' column and leave others empty.
                            'Short': '',
                            'Spread': '',
                            'Net': ''
                        }
                    ]
                    # Specific fix for Open Interest to look better:
                    # Maybe just put it in the "Long" column but labeled nicely.
                    table_data[-1] = {
                        'Type': 'Open Interest',
                        'Long': '',
                        'Short': f"**{rec.open_interest or 0}**", # Center it visually?
                        'Spread': '',
                        'Net': ''
                    }

                    # D. Gauges (COT Index & RSI)
                    fig_gauge = go.Figure()
                    
                    # COT Index Gauge
                    idx_val = rec.cot_index_nc_3yr or 50
                    fig_gauge.add_trace(go.Indicator(
                        mode = "gauge+number",
                        value = idx_val,
                        title = {'text': "COT Index (3Yr)"},
                        domain = {'x': [0, 0.45], 'y': [0, 1]},
                        gauge = {'axis': {'range': [0, 100]},
                                 'bar': {'color': "#3498db"},
                                 'steps': [
                                     {'range': [0, 20], 'color': "rgba(231, 76, 60, 0.3)"},
                                     {'range': [80, 100], 'color': "rgba(46, 204, 113, 0.3)"}],
                                 'threshold': {'line': {'color': "white", 'width': 4}, 'thickness': 0.75, 'value': idx_val}}
                    ))
                    
                    # RSI Gauge
                    rsi_val = rec.cot_rsi_13 or 50
                    fig_gauge.add_trace(go.Indicator(
                        mode = "gauge+number",
                        value = rsi_val,
                        title = {'text': "RSI (13)"},
                        domain = {'x': [0.55, 1], 'y': [0, 1]},
                        gauge = {'axis': {'range': [0, 100]},
                                 'bar': {'color': "#9b59b6"}}
                    ))
                    fig_gauge.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(l=20, r=20, t=30, b=20))
 
                    # E. Donut Charts (Long vs Short)
                    fig_donut = go.Figure()
                    
                    # Non-Comm Donut
                    nc_l = rec.non_commercial_long or 0
                    nc_s = rec.non_commercial_short or 0
                    if (nc_l + nc_s) > 0:
                        fig_donut.add_trace(go.Pie(
                            labels=['Long', 'Short'], values=[nc_l, nc_s],
                            name="Non-Commercials",
                            marker_colors=['#2ecc71', '#e74c3c'],
                            domain={'x': [0, 0.45]},
                            hole=.6,
                            title="Non-Commercials"
                        ))
                        
                    # Commercial Donut
                    c_l = rec.commercial_long or 0
                    c_s = rec.commercial_short or 0
                    if (c_l + c_s) > 0:
                         fig_donut.add_trace(go.Pie(
                            labels=['Long', 'Short'], values=[c_l, c_s],
                            name="Commercials",
                            marker_colors=['#2ecc71', '#e74c3c'],
                            domain={'x': [0.55, 1]},
                            hole=.6,
                            title="Commercials"
                        ))
                    
                    fig_donut.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=False, margin=dict(l=20, r=20, t=30, b=20))

                    return [], [], empty_fig, empty_fig, empty_fig, empty_fig, fig_price, fig_net, table_data, fig_gauge, fig_donut, debug_msg

                
                elif view_mode == 'summary':
                    # Fetch LATEST record from EACH table
                    for code, ModelClass in ASSET_MODELS.items():
                        try:
                            # Get latest by date
                            rec = ModelClass.query.order_by(ModelClass.date.desc()).first()
                            if rec:
                                data.append({
                                    'Currency': rec.currency, 
                                    'Date': rec.date.strftime('%Y-%m-%d') if rec.date else "",
                                    'Open Interest': rec.open_interest or 0,
                                    'OI Change': rec.oi_change or 0,
                                    'Net Non-Comm': rec.net_non_commercial or 0,
                                    'Non-Comm Long': rec.non_commercial_long or 0,
                                    'Non-Comm Short': rec.non_commercial_short or 0,
                                    'Non-Comm Spread': rec.non_commercial_spread or 0, # Added this back
                                    'Net NC Change': rec.net_non_commercial_change or 0,
                                    '% NC Long': rec.nc_long_pct or 0,
                                    '% NC Short': rec.nc_short_pct or 0,
                                    'Net Comm': rec.net_commercial or 0,
                                    'Comm Long': rec.commercial_long or 0,
                                    'Comm Short': rec.commercial_short or 0,
                                    'Net Comm Change': rec.net_commercial_change or 0,
                                    'Net Small': rec.net_non_reportable or 0,
                                    'Small Long': rec.non_reportable_long or 0, # Added this back
                                    'Small Short': rec.non_reportable_short or 0, # Added this back
                                    'Net Small Change': rec.net_non_reportable_change or 0,
                                    'COT Index (3Yr)': rec.cot_index_nc_3yr or 0, # Added or 0
                                    'Wilco Index': rec.cot_rsi_13 or 0, # Added this back, and or 0
                                    'RSI 13': rec.cot_rsi_13 or 0, # Added this back, and or 0
                                    'Bias': rec.bias,
                                    'Flip Signal': rec.flip_signal,
                                })
                        except Exception as e:
                            print(f"Error fetching data for {code}: {e}")
                else:
                    # Historical - Fetch ALL records for SELECTED currency
                    ModelClass = ASSET_MODELS.get(currency_select)
                    if ModelClass:
                        records = ModelClass.query.order_by(ModelClass.date.desc()).all()
                        for rec in records:
                            data.append({
                                'Currency': rec.currency, 
                                'Date': rec.date.strftime('%Y-%m-%d') if rec.date else "",
                                'Open Interest': rec.open_interest or 0,
                                'OI Change': rec.oi_change or 0,
                                'Net Non-Comm': rec.net_non_commercial or 0,
                                'Non-Comm Long': rec.non_commercial_long or 0,
                                'Non-Comm Short': rec.non_commercial_short or 0,
                                'Non-Comm Spread': rec.non_commercial_spread or 0, # Added this back
                                'Net NC Change': rec.net_non_commercial_change or 0,
                                '% NC Long': rec.nc_long_pct or 0,
                                '% NC Short': rec.nc_short_pct or 0,
                                'Net Comm': rec.net_commercial or 0,
                                'Comm Long': rec.commercial_long or 0,
                                'Comm Short': rec.commercial_short or 0,
                                'Net Comm Change': rec.net_commercial_change or 0,
                                'Net Small': rec.net_non_reportable or 0,
                                'Small Long': rec.non_reportable_long or 0, # Added this back
                                'Small Short': rec.non_reportable_short or 0, # Added this back
                                'Net Small Change': rec.net_non_reportable_change or 0,
                                'COT Index (3Yr)': rec.cot_index_nc_3yr or 0, # Added or 0
                                'Wilco Index': rec.cot_rsi_13 or 0, # Added this back, and or 0
                                'RSI 13': rec.cot_rsi_13 or 0, # Added this back, and or 0
                                'Bias': rec.bias,
                                'Flip Signal': rec.flip_signal,
                            })
                    else:
                        debug_msg = f"No model found for currency: {currency_select}"

            # Default Figures
            fig1 = go.Figure()
            fig2 = go.Figure()
            fig3 = go.Figure()
            fig4 = go.Figure()


            # Define Columns
            cols = [
                {"name": "Date", "id": "Date", "type": "text"},
                {"name": "Currency", "id": "Currency", "type": "text"},
                {"name": "Open Interest", "id": "Open Interest", "type": "numeric", "format": Format(group=',')},
                {"name": "OI Change", "id": "OI Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)}
            ]
            
            t_filter = trader_filter if view_mode == 'summary' else 'all'
            
            if t_filter in ['all', 'non-comm']:
                nc_cols = [
                    {"name": "Net Non-Comm", "id": "Net Non-Comm", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net NC Change", "id": "Net NC Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                    {"name": "NC Long", "id": "Non-Comm Long", "type": "numeric", "format": Format(group=',')},
                    {"name": "NC Short", "id": "Non-Comm Short", "type": "numeric", "format": Format(group=',')},
                ]
                if view_mode == 'historical':
                    nc_cols.append({"name": "NC Spread", "id": "Non-Comm Spread", "type": "numeric", "format": Format(group=',')})
                nc_cols.extend([
                    {"name": "% Long of NC", "id": "% NC Long", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed).symbol(Symbol.yes).symbol_suffix('%')},
                    {"name": "% Short of NC", "id": "% NC Short", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed).symbol(Symbol.yes).symbol_suffix('%')},
                ])
                cols.extend(nc_cols)
                
            if t_filter in ['all', 'comm']:
                cols.extend([
                    {"name": "Net Comm", "id": "Net Comm", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net Comm Change", "id": "Net Comm Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                    {"name": "Comm Long", "id": "Comm Long", "type": "numeric", "format": Format(group=',')},
                    {"name": "Comm Short", "id": "Comm Short", "type": "numeric", "format": Format(group=',')},
                ])
                
            if t_filter in ['all', 'non-rep']:
                small_cols = [
                    {"name": "Net Small", "id": "Net Small", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net Small Change", "id": "Net Small Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                ]
                if view_mode == 'historical':
                    small_cols.extend([
                        {"name": "Retail Long", "id": "Small Long", "type": "numeric", "format": Format(group=',')},
                        {"name": "Retail Short", "id": "Small Short", "type": "numeric", "format": Format(group=',')},
                    ])
                cols.extend(small_cols)

            if t_filter == 'all':
                cols.extend([
                    {"name": "Flip", "id": "Flip Signal", "type": "text"},
                    {"name": "Bias", "id": "Bias", "type": "text"},
                ])
            
            # --- Charts Logic ---
            
            if view_mode == 'summary':
                currencies_list = [d['Currency'] for d in data]
                
                # 1. Net Positions (Bar)
                net_nc = [d['Net Non-Comm'] for d in data]
                net_comm = [d['Net Comm'] for d in data]
                
                fig1.add_trace(go.Bar(x=currencies_list, y=net_nc, name='Net Non-Comm', marker_color='#2ecc71'))
                fig1.add_trace(go.Bar(x=currencies_list, y=net_comm, name='Net Comm', marker_color='#e74c3c'))
                fig1.update_layout(title="Latest Net Positions", barmode='group', template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                
                # 2. COT Index (Bar)
                idx_vals = [d['COT Index (3Yr)'] or 50 for d in data]
                fig2.add_trace(go.Bar(x=currencies_list, y=idx_vals, name='COT Index', marker_color='#3498db'))
                fig2.add_hline(y=80, line_dash="dash", line_color="green")
                fig2.add_hline(y=20, line_dash="dash", line_color="red")
                fig2.update_layout(title="COT Index (3Yr)", template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', yaxis=dict(range=[0, 100]))

                # 3. Weekly Change Net NC % (Bar)
                pct_changes = []
                colors = []
                text_labels = []
                
                for d in data:
                    change = d['Net NC Change']
                    current = d['Net Non-Comm']
                    previous = current - change
                    
                    if previous == 0:
                        pct = 0 
                    else:
                        pct = (change / abs(previous)) * 100
                    
                    pct_changes.append(pct)
                    colors.append('#00ff00' if pct >= 0 else '#ff0000')
                    text_labels.append(f"{pct:.1f}%")

                fig3.add_trace(go.Bar(
                    x=currencies_list, 
                    y=pct_changes, 
                    text=text_labels,
                    textposition='auto',
                    marker_color=colors,
                    name='Weekly Change %'
                ))
                fig3.update_layout(
                    title="Weekly Change Net Non-Commercial Positions % Change",
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    yaxis=dict(title='% Change')
                )

                # 4. Non-Commercial Long % vs Short % (Stacked Horizontal Bar)
                # Calculate percentages relative to Total Non-Commercial (Long + Short)
                chart4_data_processed = []
                for d in data:
                    l = d['Non-Comm Long']
                    s = d['Non-Comm Short']
                    total = l + s
                    if total > 0:
                        lp = (l / total) * 100
                        sp = (s / total) * 100
                    else:
                        lp = 0
                        sp = 0
                    
                    chart4_data_processed.append({
                        'Currency': d['Currency'],
                        'Long Pct': lp,
                        'Short Pct': sp
                    })

                # Sort by Long Pct logic
                chart4_data_processed.sort(key=lambda x: x['Long Pct'])
                
                c4_curr = [x['Currency'] for x in chart4_data_processed]
                c4_long = [x['Long Pct'] for x in chart4_data_processed]
                c4_short = [x['Short Pct'] for x in chart4_data_processed]
                
                # Text labels
                long_text = [f"{v:.0f}%" for v in c4_long]
                short_text = [f"{v:.0f}%" for v in c4_short]

                fig4.add_trace(go.Bar(
                    y=c4_curr,
                    x=c4_long,
                    name='Long %',
                    orientation='h',
                    marker_color='blue',
                    text=long_text,
                    textposition='inside'
                ))
                fig4.add_trace(go.Bar(
                    y=c4_curr,
                    x=c4_short,
                    name='Short %',
                    orientation='h',
                    marker_color='red',
                    text=short_text,
                    textposition='inside'
                ))
                
                fig4.update_layout(
                    title="COT Non-Comm Long % vs Short %",
                    barmode='stack',
                    template='plotly_dark',
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    xaxis=dict(range=[0, 100], title='Percentage')
                )

            elif view_mode == 'historical':
                # History Mode (Time Series)
                # Sort for charting
                sorted_data = sorted(data, key=lambda x: x['Date'])
                dates_list = [d['Date'] for d in sorted_data]
                
                # 1. Net Positions History
                fig1.add_trace(go.Scatter(x=dates_list, y=[d['Net Non-Comm'] for d in sorted_data], name='Net Non-Comm', fill='tozeroy', line=dict(color='#2ecc71')))
                fig1.add_trace(go.Scatter(x=dates_list, y=[d['Net Comm'] for d in sorted_data], name='Net Comm', line=dict(color='#e74c3c')))
                fig1.update_layout(title=f"Net Positions History: {currency_select}", template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')

                # 2. Indicators History
                fig2.add_trace(go.Scatter(x=dates_list, y=[d['COT Index (3Yr)'] or 0 for d in sorted_data], name='COT Index', line=dict(color='#3498db')))
                fig2.add_trace(go.Scatter(x=dates_list, y=[d['RSI 13'] or 0 for d in sorted_data], name='RSI 13', line=dict(color='#9b59b6')))
                fig2.add_hline(y=80, line_dash="dash", line_color="green")
                fig2.add_hline(y=20, line_dash="dash", line_color="red")
                fig2.update_layout(title=f"Indicators History: {currency_select}", template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', yaxis=dict(range=[0, 100]))
                
                # 3. Stacked Area of Long vs Short (Non-Comm)
                fig3.add_trace(go.Scatter(x=dates_list, y=[d['Non-Comm Long'] for d in sorted_data], name='Longs', stackgroup='one', line=dict(color='green')))
                fig3.add_trace(go.Scatter(x=dates_list, y=[d['Non-Comm Short'] for d in sorted_data], name='Shorts', stackgroup='one', line=dict(color='red')))
                fig3.update_layout(title=f"Total Positions (Long/Short): {currency_select}", template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')

                # 4. Open Interest History
                fig4.add_trace(go.Bar(x=dates_list, y=[d['Open Interest'] for d in sorted_data], name='Open Interest', marker_color='#f39c12'))
                fig4.update_layout(title=f"Open Interest History: {currency_select}", template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')

            debug_msg = f"Loaded {len(data)} rows. Mode: {view_mode}"
            # Returns: table_data, table_cols, fig1, fig2, fig3, fig4, pro_price, pro_net, pro_table_data, pro_gauge, pro_donut, debug
            return data, cols, fig1, fig2, fig3, fig4, empty_fig, empty_fig, empty_data, empty_fig, empty_fig, debug_msg
            
        except Exception as e:
            err_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
            print(err_msg)
            return [], [], empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_fig, empty_data, empty_fig, empty_fig, err_msg
    # 3. Refresh Data Callback
    @dash_app.callback(
        Output('cot-refresh-status', 'children'),
        [Input('cot-refresh-btn', 'n_clicks')],
        [State('cot-currency-select', 'value'),
         State('cot-view-tabs', 'value')]
    )
    def refresh_data(n_clicks, currency, view_mode):
        if not n_clicks:
            return ""
        
        target = currency if view_mode == 'historical' else None
        
        def run_refresh(t_asset):
            from scheduler.fetch_cot import update_cot_data
            try:
                # We do a 'light' refresh (no history zip) for speed in UI
                # Unless script is used.
                update_cot_data(current_app._get_current_object(), target_asset=t_asset, full_history=False)
            except Exception as e:
                print(f"Refresh Error: {e}")

        import threading
        # Note: Threading with Flask app context can be tricky. 
        # For simplicity in this Dash setup, we might run it sync if it's fast (Live data only).
        # Live data fetch is ~2-3 seconds.
        
        target_msg = f"for {target}" if target else "All Assets"
        
        try:
            # Running sync for immediate feedback on "Latest" data which is fast.
            from scheduler.fetch_cot import update_cot_data
            update_cot_data(current_app, target_asset=target, full_history=False)
            return f"✔ Refreshed {target_msg}"
        except Exception as e:
            return f"❌ Error: {str(e)}"
 