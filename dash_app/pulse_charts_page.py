import dash
from dash import html, dcc, Output, Input, State
import pandas as pd
import plotly.graph_objs as go
import os
from dotenv import load_dotenv
import logging
from typing import Optional

# Try to import Dash Bootstrap Components
try:
    import dash_bootstrap_components as dbc
    BOOTSTRAP = True
except ImportError:
    BOOTSTRAP = False

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), '../config.env'))
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# List of 28 major forex pairs
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD'
]
TIMEFRAMES = [
    {"label": "1 Hour", "value": "1h"},
    {"label": "4 Hour", "value": "4h"},
    {"label": "1 Day", "value": "1day"}
]

# Initialize Supabase client
supabase = None

def init_supabase():
    global supabase
    if supabase is not None:
        return True
    try:
        from supabase import create_client
        if not SUPABASE_URL or not SUPABASE_KEY:
            logger.error("Missing Supabase credentials in config.env")
            return False
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("Supabase client initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing Supabase client: {e}")
        return False

def fetch_price_data(pair: str, interval: str, limit: Optional[int] = 100) -> Optional[pd.DataFrame]:
    """
    Fetch OHLCV data for a given pair and interval from price_data table.
    If limit is None, fetch all available records. If limit is an int, fetch only that many (most recent) records.
    Returns a pandas DataFrame sorted by datetime (ascending), or None if not enough data.
    """
    logger.info(f"Attempting to fetch data for {pair} {interval} (limit={limit})")
    if not init_supabase():
        logger.error("Failed to initialize Supabase")
        return None
    try:
        query = supabase.table('price_data') \
            .select('*') \
            .eq('pair', pair) \
            .eq('interval', interval) \
            .order('datetime', desc=True)
        if limit is not None:
            query = query.limit(limit)
        result = query.execute()
        data = result.data
        logger.info(f"Fetched {len(data) if data else 0} records for {pair} {interval} (limit={limit})")
        if not data or len(data) < 20:
            logger.warning(f"Not enough data for {pair} {interval} (need at least 20, got {len(data) if data else 0})")
            return None
        df = pd.DataFrame(data)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df = df.sort_values('datetime')
        logger.info(f"Successfully processed {len(df)} records for {pair} {interval}")
        return df
    except Exception as e:
        logger.error(f"Error fetching price data for {pair} {interval}: {e}")
        return None

def make_price_chart(df, pair, interval, single_mode=False):
    """
    Create a Plotly chart for the given pair and interval with Close, SMA 20, SMA 50.
    If single_mode is True, use enhanced styling and layout.
    In single_mode, enable interactive Y-axis (price) panning and zooming.
    """
    if df is None or df.empty:
        # Remove pair/timeframe from title in single_mode
        if single_mode:
            return dcc.Graph(
                figure=go.Figure(layout=go.Layout(
                    title=None,
                    xaxis_title="Datetime",
                    yaxis_title="Price"
                )),
                config={"displayModeBar": False}
            )
        else:
            return dcc.Graph(
                figure=go.Figure(layout=go.Layout(
                    title=f"{pair} ({interval}) - No Data",
                    xaxis_title="Datetime",
                    yaxis_title="Price"
                )),
                config={"displayModeBar": False}
            )
    # --- SMA Calculation ---
    # Use min_periods for rolling so lines start as soon as enough data is available
    df['SMA20'] = df['close'].rolling(window=20, min_periods=20).mean()
    df['SMA50'] = df['close'].rolling(window=50, min_periods=50).mean()
    logger.info(f"SMA lines calculated for {pair} {interval} over {len(df)} records.")
    fig = go.Figure()
    # --- Main Close Price ---
    fig.add_trace(go.Scatter(
        x=df['datetime'], y=df['close'],
        mode='lines', name='Close Price',
        line=dict(color='#0074D9', width=3 if single_mode else 2),
        hoverinfo='x+y',
    ))
    # --- SMA 20 ---
    fig.add_trace(go.Scatter(
        x=df['datetime'], y=df['SMA20'],
        mode='lines', name='SMA 20',
        line=dict(color='orange', width=3 if single_mode else 2, dash='dash'),
        hoverinfo='x+y',
    ))
    # --- SMA 50 ---
    fig.add_trace(go.Scatter(
        x=df['datetime'], y=df['SMA50'],
        mode='lines', name='SMA 50',
        line=dict(color='green', width=3 if single_mode else 2, dash='dash'),
        hoverinfo='x+y',
    ))
    # --- Title formatting ---
    tf_label = {'1h': '1 Hour', '4h': '4 Hour', '1day': '1 Day'}.get(str(interval), str(interval))
    # chart_title = f"{pair} ({tf_label})"  # REMOVE from single_mode
    # --- Layout ---
    if single_mode:
        # Enable interactive Y-axis (price) panning and zooming
        fig.update_layout(
            title=None,  # Remove title in single chart mode
            xaxis=dict(
                title=dict(text="Datetime", font=dict(size=20)),
                tickfont=dict(size=16),
                showgrid=True, gridcolor="#e5e5e5",
                zeroline=False,
                rangeslider=dict(visible=True),
                type="date",
            ),
            yaxis=dict(
                title=dict(text="Price", font=dict(size=20)),
                tickfont=dict(size=16),
                showgrid=True, gridcolor="#e5e5e5",
                zeroline=False,
                tickformat=".5f",
                fixedrange=False,  # Allow vertical panning/zooming
                scaleanchor=None,  # Allow independent Y-axis zoom
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom", y=1.02, xanchor="center", x=0.5,
                font=dict(size=18)
            ),
            margin=dict(l=40, r=40, t=40, b=40),  # Reduce top margin
            height=700,
            font=dict(family="'Segoe UI', 'Roboto', 'Arial', sans-serif", size=18, color="#222"),
            plot_bgcolor="#f8f9fa",
            paper_bgcolor="#f8f9fa",
            hovermode="x unified",
            transition={'duration': 500},
            dragmode='pan',  # Default to pan mode
        )
        # Enable scrollZoom and modebar for full axis interactivity
        return dcc.Graph(
            figure=fig,
            config={
                "displayModeBar": True,  # Show modebar for zoom/pan tools
                "scrollZoom": True,      # Enable mousewheel/trackpad zoom
                "doubleClick": "reset", # Double-click to reset axes
            }
        )
    else:
        fig.update_layout(
            title=f"{pair} ({tf_label})",
            xaxis_title="Datetime",
            yaxis_title="Price",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=40, b=20),
            height=300,
            font=dict(family="inherit", size=13),
            plot_bgcolor="#f8f9fa",
            paper_bgcolor="#f8f9fa",
            yaxis=dict(tickformat=".5f"),
        )
    return dcc.Graph(figure=fig, config={"displayModeBar": False})

# --- Info Box for Single Chart Mode ---
def make_pair_timeframe_box(pair, interval):
    """
    Returns a styled info box/card displaying the selected pair and timeframe.
    Uses Dash Bootstrap Components if available, else falls back to html.Div.
    """
    tf_label = {'1h': '1 Hour', '4h': '4 Hour', '1day': '1 Day'}.get(str(interval), str(interval))
    box_content = [
        html.Div([
            html.Span("Pair:", style={"fontWeight": "bold", "marginRight": "8px"}),
            html.Span(pair, style={"fontFamily": "'Segoe UI', 'Roboto', 'Arial', sans-serif", "fontSize": "1.1rem"}),
            html.Span(" | ", style={"margin": "0 12px", "color": "#888"}),
            html.Span("Timeframe:", style={"fontWeight": "bold", "marginRight": "8px"}),
            html.Span(tf_label, style={"fontFamily": "'Segoe UI', 'Roboto', 'Arial', sans-serif", "fontSize": "1.1rem"}),
        ], style={"display": "flex", "alignItems": "center", "justifyContent": "center", "flexWrap": "wrap"})
    ]
    if BOOTSTRAP:
        return dbc.Card([
            dbc.CardBody(box_content)
        ], style={
            "background": "#f8f9fa",
            "border": "1px solid #e3e6ea",
            "borderRadius": "12px",
            "boxShadow": "0 1px 6px rgba(0,0,0,0.04)",
            "marginBottom": "18px",
            "padding": "0.5rem 0.5rem"
        }, className="mb-3 text-center")
    else:
        return html.Div(box_content, style={
            "background": "#f8f9fa",
            "border": "1px solid #e3e6ea",
            "borderRadius": "12px",
            "boxShadow": "0 1px 6px rgba(0,0,0,0.04)",
            "marginBottom": "18px",
            "padding": "0.5rem 0.5rem",
            "textAlign": "center"
        })

# --- Dash Layout ---
def get_layout():
    mode_toggle = dcc.RadioItems(
        id="pulse-charts-mode-toggle",
        options=[
            {"label": "All Charts", "value": "all"},
            {"label": "Single Chart", "value": "single"}
        ],
        value="all",
        labelStyle={"display": "inline-block", "marginRight": "20px", "fontWeight": "bold"},
        style={"marginBottom": "1.5rem", "textAlign": "center"}
    )
    # Add dcc.Store for selected pair and timeframe
    stores = [
        dcc.Store(id="pulse-charts-store-single-pair"),
        dcc.Store(id="pulse-charts-store-single-timeframe"),
        dcc.Store(id="pulse-charts-store-all-timeframe")
    ]
    if BOOTSTRAP:
        layout = dbc.Container([
            html.H2("Pulse Price Charts", className="mt-4 mb-4 text-center"),
            mode_toggle,
            *stores,
            html.Div(id="pulse-charts-controls"),
            dbc.Row([
                dbc.Col([
                    dcc.Loading(
                        id="pulse-charts-loading",
                        type="circle",
                        children=html.Div(id="pulse-charts-grid")
                    )
                ], width=12),
            ], className="mt-4"),
        ], fluid=True)
    else:
        layout = html.Div([
            html.H2("Pulse Price Charts", style={"textAlign": "center", "marginTop": 30, "marginBottom": 30}),
            mode_toggle,
            *stores,
            html.Div(id="pulse-charts-controls"),
            dcc.Loading(
                id="pulse-charts-loading",
                type="circle",
                children=html.Div(id="pulse-charts-grid")
            ),
        ])
    return layout

def layout():
    return get_layout()

def register_callbacks(app):
    # Store selected pair/timeframe on change
    @app.callback(
        Output("pulse-charts-store-single-pair", "data"),
        [Input("pulse-charts-single-pair-dropdown", "value")],
        prevent_initial_call=True
    )
    def store_single_pair(pair):
        return pair

    @app.callback(
        Output("pulse-charts-store-single-timeframe", "data"),
        [Input("pulse-charts-single-timeframe-dropdown", "value")],
        prevent_initial_call=True
    )
    def store_single_timeframe(tf):
        return tf

    @app.callback(
        Output("pulse-charts-store-all-timeframe", "data"),
        [Input("pulse-charts-timeframe-dropdown", "value")],
        prevent_initial_call=True
    )
    def store_all_timeframe(tf):
        return tf

    # Controls callback now uses store values
    @app.callback(
        Output('pulse-charts-controls', 'children'),
        [Input('pulse-charts-mode-toggle', 'value')],
        [State('pulse-charts-store-all-timeframe', 'data'),
         State('pulse-charts-store-single-pair', 'data'),
         State('pulse-charts-store-single-timeframe', 'data')]
    )
    def update_controls(mode, all_tf, single_pair, single_tf):
        # Set defaults if None
        if single_pair is None:
            single_pair = FOREX_PAIRS[0]
        if single_tf is None:
            single_tf = "1h"
        if all_tf is None:
            all_tf = "1h"
        if mode == 'all':
            return [
                dcc.Dropdown(
                    id="pulse-charts-timeframe-dropdown",
                    options=TIMEFRAMES,
                    value=all_tf or "1h",
                    clearable=False,
                    style={"width": 200, "display": "inline-block", "marginRight": 20}
                ),
                html.Button("Load Charts", id="pulse-charts-load-btn", style={"display": "inline-block"}),
                dcc.Dropdown(
                    id="pulse-charts-single-pair-dropdown",
                    options=[{"label": p, "value": p} for p in FOREX_PAIRS],
                    value=single_pair,
                    clearable=False,
                    style={"width": 200, "display": "none"}
                ),
                dcc.Dropdown(
                    id="pulse-charts-single-timeframe-dropdown",
                    options=TIMEFRAMES,
                    value=single_tf,
                    clearable=False,
                    style={"width": 200, "display": "none"}
                ),
                html.Button("Load Chart", id="pulse-charts-single-load-btn", style={"display": "none"})
            ]
        else:
            return [
                dcc.Dropdown(
                    id="pulse-charts-timeframe-dropdown",
                    options=TIMEFRAMES,
                    value=all_tf,
                    clearable=False,
                    style={"width": 200, "display": "none"}
                ),
                html.Button("Load Charts", id="pulse-charts-load-btn", style={"display": "none"}),
                dcc.Dropdown(
                    id="pulse-charts-single-pair-dropdown",
                    options=[{"label": p, "value": p} for p in FOREX_PAIRS],
                    value=single_pair,
                    clearable=False,
                    style={"width": 200, "display": "inline-block", "marginRight": 20}
                ),
                dcc.Dropdown(
                    id="pulse-charts-single-timeframe-dropdown",
                    options=TIMEFRAMES,
                    value=single_tf,
                    clearable=False,
                    style={"width": 200, "display": "inline-block", "marginRight": 20}
                ),
                html.Button("Load Chart", id="pulse-charts-single-load-btn", style={"display": "inline-block"})
            ]

    # Update charts using stored values
    @app.callback(
        Output('pulse-charts-grid', 'children'),
        [Input('pulse-charts-load-btn', 'n_clicks'),
         Input('pulse-charts-single-load-btn', 'n_clicks')],
        [State('pulse-charts-mode-toggle', 'value'),
         State('pulse-charts-store-all-timeframe', 'data'),
         State('pulse-charts-store-single-pair', 'data'),
         State('pulse-charts-store-single-timeframe', 'data'),
         State('pulse-charts-single-pair-dropdown', 'value'),
         State('pulse-charts-single-timeframe-dropdown', 'value'),
         State('pulse-charts-timeframe-dropdown', 'value')]
    )
    def update_charts(n_all, n_single, mode, all_timeframe, single_pair, single_timeframe, dropdown_pair, dropdown_tf, dropdown_all_tf):
        ctx = dash.callback_context
        if not ctx.triggered:
            return html.Div("No charts loaded yet. Select a mode and click the load button.")
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        logger.info(f"Trigger: {trigger_id}, Mode: {mode}")
        # Always use the most recent value: dropdown if available, else store, else default
        if mode == 'all':
            tf = all_timeframe or dropdown_all_tf or "1h"
        else:
            tf = single_timeframe or dropdown_tf or "1h"
            pair = single_pair or dropdown_pair or FOREX_PAIRS[0]
        if trigger_id == 'pulse-charts-load-btn' and mode == 'all':
            if not tf:
                return html.Div("Please select a timeframe first.")
            logger.info(f"[All Charts] Loading price charts for all pairs, timeframe: {tf}")
            charts = []
            for pair in FOREX_PAIRS:
                # Fetch only the latest 100 candles for All Charts mode
                df = fetch_price_data(pair, tf, limit=None)
                chart = make_price_chart(df, pair, tf)
                if BOOTSTRAP:
                    charts.append(dbc.Col(dbc.Card([
                        dbc.CardBody([
                            chart
                        ])
                    ], className="mb-4"), width=4))
                else:
                    charts.append(html.Div(chart, style={"width": "32%", "display": "inline-block", "verticalAlign": "top", "margin": "0.5%"}))
            if BOOTSTRAP:
                grid = dbc.Row(charts, className="g-4 flex-wrap")
            else:
                grid = html.Div(charts, style={"width": "100%", "textAlign": "center", "overflowX": "auto"})
            logger.info(f"[All Charts] Rendered {len(charts)} charts.")
            return grid
        elif trigger_id == 'pulse-charts-single-load-btn' and mode == 'single':
            if not pair or not tf:
                return html.Div("Please select both pair and timeframe first.")
            logger.info(f"[Single Chart] Loading price chart for {pair}, timeframe: {tf}")
            # Fetch ALL records for single chart mode (no limit)
            df = fetch_price_data(pair, tf, limit=None)
            chart = make_price_chart(df, pair, tf, single_mode=True)
            info_box = make_pair_timeframe_box(pair, tf)
            if BOOTSTRAP:
                return dbc.Row([
                    dbc.Col(dbc.Card([
                        dbc.CardBody([
                            info_box,
                            chart
                        ])
                    ], className="mb-4", style={
                        "boxShadow": "0 2px 12px rgba(0,0,0,0.08)",
                        "borderRadius": "16px",
                        "background": "#fff",
                        "padding": "32px"
                    }), width=8, style={"margin": "0 auto", "padding": "32px 0"})
                ], justify="center", style={"marginTop": "32px", "marginBottom": "32px"})
            else:
                return html.Div([
                    info_box,
                    chart
                ], style={
                    "width": "80%", "margin": "40px auto", "background": "#fff", "borderRadius": "16px",
                    "boxShadow": "0 2px 12px rgba(0,0,0,0.08)", "padding": "32px"
                })
        else:
            return html.Div("No charts loaded yet. Select a mode and click the load button.") 