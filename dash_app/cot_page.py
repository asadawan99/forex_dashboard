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
            
        ], style={'backgroundColor': '#34495e', 'padding': '20px', 'borderRadius': '8px'})
        
    ], style={'backgroundColor': '#1a252f', 'minHeight': '100vh', 'padding': '20px'})

# Callbacks
def register_callbacks(dash_app):
    
    # 1. Update Visibility of Filters based on Tab
    @dash_app.callback(
        [Output('summary-filters-container', 'style'),
         Output('historical-filters-container', 'style')],
        [Input('cot-view-tabs', 'value')]
    )
    def toggle_filters(selected_tab):
        if selected_tab == 'summary':
            return {'display': 'block'}, {'display': 'none'}
        else:
            return {'display': 'none'}, {'display': 'block'}

    # 2. Main Update Callback
    # --- Callbacks ---
    
    @dash_app.callback(
        [Output('cot-data-table', 'data'),
         Output('cot-data-table', 'columns'),
         Output('cot-positions-chart', 'figure'),
         Output('cot-index-chart', 'figure'),
         Output('cot-net-change-pct-chart', 'figure'),
         Output('cot-long-short-pct-chart', 'figure'),
         Output('cot-debug-output', 'children')],
        [Input('cot-view-tabs', 'value'),
         Input('cot-trader-filter', 'value'), 
         Input('cot-currency-select', 'value')] 
    )
    def update_dashboard(view_mode, trader_filter, currency_select):
        debug_msg = "Status: OK"
        try:
            from db.models import ASSET_MODELS
            
            data = []
            
            # --- FETCH DATA ---
            with current_app.app_context():
                if view_mode == 'summary':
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
                cols.extend([
                    {"name": "Net Non-Comm", "id": "Net Non-Comm", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net NC Change", "id": "Net NC Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                    {"name": "NC Long", "id": "Non-Comm Long", "type": "numeric", "format": Format(group=',')},
                    {"name": "NC Short", "id": "Non-Comm Short", "type": "numeric", "format": Format(group=',')},
                    {"name": "% Long", "id": "% NC Long", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed).symbol(Symbol.yes).symbol_suffix('%')},
                ])
                
            if t_filter in ['all', 'comm']:
                cols.extend([
                    {"name": "Net Comm", "id": "Net Comm", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net Comm Change", "id": "Net Comm Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                    {"name": "Comm Long", "id": "Comm Long", "type": "numeric", "format": Format(group=',')},
                    {"name": "Comm Short", "id": "Comm Short", "type": "numeric", "format": Format(group=',')},
                ])
                
            if t_filter in ['all', 'non-rep']:
                cols.extend([
                    {"name": "Net Small", "id": "Net Small", "type": "numeric", "format": Format(group=',')},
                    {"name": "Net Small Change", "id": "Net Small Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
                ])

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

            else:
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
            return data, cols, fig1, fig2, fig3, fig4, debug_msg
            
        except Exception as e:
            err_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
            print(err_msg)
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
 