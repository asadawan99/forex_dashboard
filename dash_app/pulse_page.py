import dash
from dash import html, dcc, dash_table
from dash.dependencies import Input, Output, State
import pandas as pd
import os
from dotenv import load_dotenv
from datetime import datetime
import logging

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

# --- Data Fetching and Processing ---
def fetch_pulse_scores(timeframe):
    """
    Fetch all pulse_scores for the selected timeframe from Supabase.
    Returns a DataFrame with all 28 pairs.
    """
    if not init_supabase():
        return pd.DataFrame()
    try:
        result = supabase.table('pulse_scores') \
            .select('*') \
            .eq('timeframe', timeframe) \
            .execute()
        data = result.data
        if not data:
            logger.warning(f"No pulse_scores found for timeframe {timeframe}")
            return pd.DataFrame()
        df = pd.DataFrame(data)
        logger.info(f"Fetched {len(df)} pulse_scores for {timeframe}")
        return df
    except Exception as e:
        logger.error(f"Error fetching pulse_scores: {e}")
        return pd.DataFrame()

def calculate_summary_table(df):
    """
    Calculate summary table: sum base and quote scores per currency.
    Returns a DataFrame with columns [Currency, Score], sorted descending.
    """
    if df.empty:
        return pd.DataFrame(columns=["Currency", "Score"])
    currency_scores = {}
    for _, row in df.iterrows():
        base = row['base_currency']
        quote = row['quote_currency']
        base_score = row['base_score']
        quote_score = row['quote_score']
        currency_scores[base] = currency_scores.get(base, 0) + base_score
        currency_scores[quote] = currency_scores.get(quote, 0) + quote_score
    summary = pd.DataFrame([
        {"Currency": c, "Score": s} for c, s in currency_scores.items()
    ])
    summary = summary.sort_values("Score", ascending=False).reset_index(drop=True)
    return summary

def calculate_best_pairs_table(df, summary_df):
    """
    For all possible pairs in the data, calculate Score Difference as abs(Base Currency Score - Quote Currency Score) from the summary.
    Trend Type is Bullish if Base Score > Quote Score, Bearish if Base Score < Quote Score.
    Returns a DataFrame with columns [Pair, Score Difference, Trend Type].
    """
    if df.empty or summary_df.empty:
        return pd.DataFrame(columns=["Pair", "Score Difference", "Trend Type"])
    # Build a lookup for currency scores from summary
    currency_score_map = {row['Currency']: row['Score'] for _, row in summary_df.iterrows()}
    best_pairs = []
    for _, row in df.iterrows():
        pair = row['pair']
        base = row['base_currency']
        quote = row['quote_currency']
        base_total = currency_score_map.get(base, 0)
        quote_total = currency_score_map.get(quote, 0)
        score_diff = abs(base_total - quote_total)
        trend = 'Bullish' if base_total > quote_total else 'Bearish'
        best_pairs.append({
            "Pair": pair,
            "Score Difference": score_diff,
            "Trend Type": trend
        })
    best_pairs = pd.DataFrame(best_pairs)
    best_pairs = best_pairs.sort_values("Score Difference", ascending=False).reset_index(drop=True)
    return best_pairs

# --- Dash Layout ---
def get_layout():
    timeframe_options = [
        {"label": "1 Hour", "value": "1h"},
        {"label": "4 Hour", "value": "4h"},
        {"label": "1 Day", "value": "1day"}
    ]
    if BOOTSTRAP:
        layout = dbc.Container([
            html.H2("Currency Pulse Analysis", className="mt-4 mb-4 text-center"),
            dbc.Row([
                dbc.Col([
                    dcc.Dropdown(
                        id="pulse-timeframe-dropdown",
                        options=timeframe_options,
                        value="1h",
                        clearable=False,
                        style={"marginBottom": "1rem"}
                    ),
                ], width=3),
                dbc.Col([
                    dbc.Button("Load Data", id="pulse-load-btn", color="primary", className="me-2"),
                ], width=2),
            ], justify="center"),
            dbc.Row([
                dbc.Col([
                    html.H4("Summary", className="mb-3 text-center"),
                    html.Div(id="pulse-summary-table-container")
                ], md=6),
                dbc.Col([
                    html.H4("Best Pairs", className="mb-3 text-center"),
                    html.Div(id="pulse-best-pairs-table-container")
                ], md=6),
            ], className="mt-4"),
        ], fluid=True)
    else:
        layout = html.Div([
            html.H2("Currency Pulse Analysis", style={"textAlign": "center", "marginTop": 30, "marginBottom": 30}),
            html.Div([
                dcc.Dropdown(
                    id="pulse-timeframe-dropdown",
                    options=timeframe_options,
                    value="1h",
                    clearable=False,
                    style={"width": 200, "display": "inline-block", "marginRight": 20}
                ),
                html.Button("Load Data", id="pulse-load-btn", style={"display": "inline-block"}),
            ], style={"textAlign": "center"}),
            html.Div([
                html.Div([
                    html.H4("Summary", style={"textAlign": "center", "marginBottom": 15}),
                    html.Div(id="pulse-summary-table-container")
                ], style={"width": "48%", "display": "inline-block", "verticalAlign": "top"}),
                html.Div([
                    html.H4("Best Pairs", style={"textAlign": "center", "marginBottom": 15}),
                    html.Div(id="pulse-best-pairs-table-container")
                ], style={"width": "48%", "display": "inline-block", "verticalAlign": "top", "marginLeft": "4%"}),
            ], style={"marginTop": 40, "marginBottom": 40, "width": "100%", "display": "flex", "justifyContent": "center"}),
        ])
    return layout

# --- Table Generators ---
def make_summary_table(df):
    if df.empty:
        return html.Div("No data available.")
    style_data_conditional = [
        {
            'if': {'filter_query': '{Score} > 0', 'column_id': 'Score'},
            'backgroundColor': '#e6ffe6', 'color': '#228B22', 'fontWeight': 'bold'
        },
        {
            'if': {'filter_query': '{Score} < 0', 'column_id': 'Score'},
            'backgroundColor': '#ffe6e6', 'color': '#b22222', 'fontWeight': 'bold'
        },
    ]
    return dash_table.DataTable(
        columns=[{"name": "Currency", "id": "Currency"}, {"name": "Score", "id": "Score"}],
        data=df.to_dict('records'),
        style_cell={'textAlign': 'center', 'fontFamily': 'inherit', 'fontSize': 16},
        style_header={'backgroundColor': '#f8f9fa', 'fontWeight': 'bold'},
        style_data_conditional=style_data_conditional,
        style_table={'overflowX': 'auto', 'borderRadius': '8px', 'overflow': 'hidden'},
    )

def make_best_pairs_table(df):
    if df.empty:
        return html.Div("No data available.")
    style_data_conditional = [
        {
            'if': {'filter_query': '{Trend Type} = "Bullish"'},
            'backgroundColor': '#e6ffe6', 'color': '#228B22', 'fontWeight': 'bold'
        },
        {
            'if': {'filter_query': '{Trend Type} = "Bearish"'},
            'backgroundColor': '#ffe6e6', 'color': '#b22222', 'fontWeight': 'bold'
        },
    ]
    return dash_table.DataTable(
        columns=[{"name": "Pair", "id": "Pair"},
                 {"name": "Score Difference", "id": "Score Difference"},
                 {"name": "Trend Type", "id": "Trend Type"}],
        data=df.to_dict('records'),
        style_cell={'textAlign': 'center', 'fontFamily': 'inherit', 'fontSize': 16},
        style_header={'backgroundColor': '#f8f9fa', 'fontWeight': 'bold'},
        style_data_conditional=style_data_conditional,
        style_table={'overflowX': 'auto', 'borderRadius': '8px', 'overflow': 'hidden'},
    )

# --- Dash App Layout and Callbacks ---
def layout():
    return get_layout()

def register_callbacks(app):
    @app.callback(
        [Output('pulse-summary-table-container', 'children'),
         Output('pulse-best-pairs-table-container', 'children')],
        [Input('pulse-load-btn', 'n_clicks')],
        [State('pulse-timeframe-dropdown', 'value')]
    )
    def update_tables(n_clicks, timeframe):
        if n_clicks is None or not timeframe:
            return html.Div("No data loaded yet."), html.Div("No data loaded yet.")
        logger.info(f"Loading Pulse Analysis data for timeframe: {timeframe}")
        df = fetch_pulse_scores(timeframe)
        summary_df = calculate_summary_table(df)
        best_pairs_df = calculate_best_pairs_table(df, summary_df)
        logger.info(f"Summary table rows: {len(summary_df)}; Best pairs table rows: {len(best_pairs_df)}")
        return make_summary_table(summary_df), make_best_pairs_table(best_pairs_df) 