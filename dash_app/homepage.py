import dash
from dash import html, dash_table, dcc
from dash.dependencies import Input, Output, State
import pandas as pd
import plotly.graph_objs as go
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from supabase import create_client
import logging
import pytz

# --- IMPORT LOGIC FROM ANALYSIS PAGES ---
from .pulse_page import (
    fetch_pulse_scores, calculate_summary_table, calculate_best_pairs_table, make_summary_table, make_best_pairs_table
)
from .csi_page import (
    fetch_csi_data, make_compact_csi_table, CURRENCIES
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), '../config.env'))
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

# --- TIMEFRAMES ---
TIMEFRAMES = ['1h', '4h', '1day']

# --- DATA CACHING (in-memory for Dash session) ---
# This is a simple cache for the session; for production, use dcc.Store or server-side cache
_pulse_cache = {}
_csi_cache = {}

def fetch_csi_data_any(tf):
    """Fetch CSI data for a timeframe, but do NOT require at least 10 rows (for homepage)."""
    from .csi_page import init_supabase
    if not init_supabase():
        return pd.DataFrame()
    try:
        from supabase import create_client
        result = create_client(SUPABASE_URL, SUPABASE_KEY).table('csi_data') \
            .select('currency,csi_timestamp,timeframe,strength') \
            .eq('timeframe', tf) \
            .order('csi_timestamp', desc=True) \
            .execute()
        data = result.data
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df['csi_timestamp'] = pd.to_datetime(df['csi_timestamp'])
        df['strength'] = pd.to_numeric(df['strength'], errors='coerce')
        df = df.sort_values(by='csi_timestamp', ascending=True)
        return df
    except Exception as e:
        logger.error(f"Error fetching CSI data for homepage: {e}")
        return pd.DataFrame()

def cache_all_csi_data():
    for tf in TIMEFRAMES:
        df = fetch_csi_data_any(tf)
        _csi_cache[tf] = df

def get_cached_pulse(tf):
    return _pulse_cache.get(tf, pd.DataFrame())

def get_cached_csi(tf):
    return _csi_cache.get(tf, pd.DataFrame())

def cache_all_pulse_data():
    for tf in TIMEFRAMES:
        df = fetch_pulse_scores(tf)
        _pulse_cache[tf] = df

def fetch_csi_latest_points():
    """Fetch the latest 3 datapoints for each currency and each timeframe from csi_data."""
    from .csi_page import init_supabase
    if not init_supabase():
        return pd.DataFrame()
    try:
        from supabase import create_client
        all_rows = []
        for tf in TIMEFRAMES:
            for cur in CURRENCIES:
                result = create_client(SUPABASE_URL, SUPABASE_KEY).table('csi_data') \
                    .select('currency,csi_timestamp,timeframe,strength') \
                    .eq('timeframe', tf) \
                    .eq('currency', cur) \
                    .order('csi_timestamp', desc=True) \
                    .limit(3) \
                    .execute()
                data = result.data
                if data:
                    all_rows.extend(data)
        if not all_rows:
            return pd.DataFrame()
        df = pd.DataFrame(all_rows)
        df['csi_timestamp'] = pd.to_datetime(df['csi_timestamp'])
        df['strength'] = pd.to_numeric(df['strength'], errors='coerce')
        return df.sort_values(['csi_timestamp'], ascending=False)
    except Exception as e:
        logger.error(f"Error fetching CSI data for homepage: {e}")
        return pd.DataFrame()

def create_csi_long_table():
    df = fetch_csi_latest_points()
    if df.empty:
        return dash_table.DataTable(
            id='csi-table',
            columns=[{"name": "No CSI Data Available", "id": "no_data"}],
            data=[{"no_data": "No CSI data available"}],
            style_table={'height': '300px'},
            style_cell={'textAlign': 'center'}
        )
    # Build columns
    columns = [
        {"name": "Time", "id": "Time"},
        {"name": "Interval", "id": "Interval"},
        {"name": "Currency", "id": "Currency"},
        {"name": "Strength", "id": "Strength", "type": "numeric", "format": {"specifier": ".2f"}}
    ]
    # Prepare data
    table_data = []
    for _, row in df.iterrows():
        table_data.append({
            "Time": row['csi_timestamp'].strftime('%Y-%m-%d %H:%M'),
            "Interval": row['timeframe'],
            "Currency": row['currency'],
            "Strength": row['strength']
        })
    # Conditional formatting
    style_data_conditional = [
        {
            'if': {'filter_query': '{Strength} <= 10', 'column_id': 'Strength'},
            'backgroundColor': '#ffcccc', 'color': '#b22222', 'fontWeight': 'bold'
        },
        {
            'if': {'filter_query': '{Strength} >= 90', 'column_id': 'Strength'},
            'backgroundColor': '#ccffcc', 'color': '#228B22', 'fontWeight': 'bold'
        }
    ]
    return dash_table.DataTable(
        id='csi-table',
        columns=columns,
        data=table_data,
        style_table={'height': '300px'},
        style_cell={'textAlign': 'center'},
        style_data_conditional=style_data_conditional
    )

def fetch_csi_wide_points():
    """Fetch the latest 3 unique timestamps for each timeframe, and build a wide table as in the image."""
    from .csi_page import init_supabase
    if not init_supabase():
        return pd.DataFrame()
    try:
        from supabase import create_client
        all_rows = []
        for tf in TIMEFRAMES:
            result = create_client(SUPABASE_URL, SUPABASE_KEY).table('csi_data') \
                .select('currency,csi_timestamp,timeframe,strength') \
                .eq('timeframe', tf) \
                .order('csi_timestamp', desc=True) \
                .execute()
            data = result.data
            if not data:
                continue
            df = pd.DataFrame(data)
            df['csi_timestamp'] = pd.to_datetime(df['csi_timestamp'])
            df['strength'] = pd.to_numeric(df['strength'], errors='coerce')
            # Get latest 3 unique timestamps for this timeframe
            latest_times = df['csi_timestamp'].drop_duplicates().sort_values(ascending=False).head(3)
            df_recent = df[df['csi_timestamp'].isin(latest_times)]
            all_rows.append(df_recent)
        if not all_rows:
            return pd.DataFrame()
        df_all = pd.concat(all_rows)
        return df_all
    except Exception as e:
        logger.error(f"Error fetching CSI data for homepage wide table: {e}")
        return pd.DataFrame()

def create_csi_wide_table():
    df = fetch_csi_wide_points()
    if df.empty:
        return dash_table.DataTable(
            id='csi-table',
            columns=[{"name": "No CSI Data Available", "id": "no_data"}],
            data=[{"no_data": "No CSI data available"}],
            style_table={'height': '300px'},
            style_cell={'textAlign': 'center'}
        )
    # Build rows grouped by interval: 1h, 4h, 1day (each 3 rows, newest first)
    rows = []
    interval_order = ['1h', '4h', '1day']
    for tf in interval_order:
        df_tf = df[df['timeframe'] == tf]
        # Get latest 3 unique timestamps for this TF
        latest_times = df_tf['csi_timestamp'].drop_duplicates().sort_values(ascending=False).head(3)
        for ts in latest_times:
            row = {'Time': '', 'Interval': tf}
            df_row = df_tf[df_tf['csi_timestamp'] == ts]
            # Show the exact timestamp as string
            row['Time'] = str(ts)
            for cur in CURRENCIES:
                val = df_row[df_row['currency'] == cur]['strength']
                row[cur] = float(val.values[0]) if not val.empty else None
            rows.append(row)
    columns = (
        [{"name": "Time", "id": "Time"}, {"name": "Interval", "id": "Interval"}] +
        [{"name": cur, "id": cur, "type": "numeric", "format": {"specifier": ".2f"}} for cur in CURRENCIES]
    )
    # Conditional formatting
    style_data_conditional = [
        {
            'if': {'filter_query': f'{{{cur}}} <= 10', 'column_id': cur},
            'backgroundColor': '#ffcccc', 'color': '#b22222', 'fontWeight': 'bold'
        } for cur in CURRENCIES
    ] + [
        {
            'if': {'filter_query': f'{{{cur}}} >= 90', 'column_id': cur},
            'backgroundColor': '#ccffcc', 'color': '#228B22', 'fontWeight': 'bold'
        } for cur in CURRENCIES
    ]
    return dash_table.DataTable(
        id='csi-table',
        columns=columns,
        data=rows,
        style_table={'height': '300px', 'overflowX': 'auto'},
        style_cell={'textAlign': 'center'},
        style_data_conditional=style_data_conditional
    )

# --- HOMEPAGE LAYOUT ---
def create_homepage_layout():
    return html.Div([
        html.H1("Forex Dashboard", style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '30px'}),
        html.Div([
            html.Div([
                html.H3("Pulse Best Picks", style={'textAlign': 'center', 'color': '#34495e', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("Timeframe: ", style={'marginRight': '10px', 'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='best-picks-timeframe-dropdown',
                        options=[{'label': tf, 'value': tf} for tf in TIMEFRAMES],
                        value='4h',
                        clearable=False,
                        style={'width': '120px', 'display': 'inline-block'}
                    )
                ], style={'marginBottom': '15px', 'textAlign': 'center'}),
                html.Div(id='best-picks-table-container')
            ], style={'width': '33%', 'display': 'inline-block', 'verticalAlign': 'top', 'padding': '15px'}),
            html.Div([
                html.H3("Pulse", style={'textAlign': 'center', 'color': '#34495e', 'marginBottom': '15px'}),
                html.Div([
                    html.Label("Timeframe: ", style={'marginRight': '10px', 'fontWeight': 'bold'}),
                    dcc.Dropdown(
                        id='pulse-timeframe-dropdown',
                        options=[{'label': tf, 'value': tf} for tf in TIMEFRAMES],
                        value='4h',
                        clearable=False,
                        style={'width': '120px', 'display': 'inline-block'}
                    )
                ], style={'marginBottom': '15px', 'textAlign': 'center'}),
                html.Div(id='pulse-table-container')
            ], style={'width': '33%', 'display': 'inline-block', 'verticalAlign': 'top', 'padding': '15px'}),
            html.Div([
                html.H3("CSI Data", style={'textAlign': 'center', 'color': '#34495e', 'marginBottom': '15px'}),
                html.Div(id='csi-table-container', children=create_csi_wide_table())
            ], style={'width': '33%', 'display': 'inline-block', 'verticalAlign': 'top', 'padding': '15px'})
        ], style={'marginBottom': '30px'}),
        
        # New COT Weekly Summary Section
        html.Div(id='cot-summary-container', style={'marginTop': '30px', 'width': '100%'})
        
    ], style={'padding': '20px', 'backgroundColor': '#f8f9fa'})

layout = create_homepage_layout()

# --- CALLBACKS ---
def register_callbacks(dash_app):
    # On first load, cache all data
    cache_all_pulse_data()
    cache_all_csi_data()

    @dash_app.callback(
        Output('pulse-table-container', 'children'),
        Input('pulse-timeframe-dropdown', 'value')
    )
    def update_pulse_table(timeframe):
        df = get_cached_pulse(timeframe)
        summary_df = calculate_summary_table(df)
        return make_summary_table(summary_df)

    @dash_app.callback(
        Output('best-picks-table-container', 'children'),
        Input('best-picks-timeframe-dropdown', 'value')
    )
    def update_best_picks_table(timeframe):
        df = get_cached_pulse(timeframe)
        summary_df = calculate_summary_table(df)
        best_pairs_df = calculate_best_pairs_table(df, summary_df)
        # Only show pairs with Score Difference > 5
        if not best_pairs_df.empty and 'Score Difference' in best_pairs_df.columns:
            best_pairs_df = best_pairs_df[best_pairs_df['Score Difference'] > 5]
        return make_best_pairs_table(best_pairs_df)

    @dash_app.callback(
        Output('cot-summary-container', 'children'),
        Input('cot-summary-container', 'id')
    )
    def update_cot_summary(_):
        from db.models import ASSET_MODELS
        from flask import current_app
        from dash.dash_table.Format import Format, Scheme, Sign, Symbol

        data = []
        try:
            with current_app.app_context():
                for code, ModelClass in ASSET_MODELS.items():
                    try:
                        rec = ModelClass.query.order_by(ModelClass.date.desc()).first()
                        if rec:
                            data.append({
                                'Currency': rec.currency, 
                                'Date': rec.date.strftime('%Y-%m-%d') if rec.date else "",
                                'Open Interest': rec.open_interest or 0,
                                'Net Non-Comm': rec.net_non_commercial or 0,
                                'Net NC Change': rec.net_non_commercial_change or 0,
                                'NC Long': rec.non_commercial_long or 0,
                                'NC Short': rec.non_commercial_short or 0,
                                '% Long of NC': rec.nc_long_pct or 0,
                                '% Short of NC': rec.nc_short_pct or 0,
                                'Net Comm': rec.net_commercial or 0,
                                'Net Comm Change': rec.net_commercial_change or 0,
                                'Net Small': rec.net_non_reportable or 0,
                                'COT Index (3Yr)': rec.cot_index_nc_3yr or 0,
                                'Flip Signal': rec.flip_signal,
                                'Bias': rec.bias,
                            })
                    except Exception as e:
                        logger.error(f"Error fetching data for {code}: {e}")
        except Exception as e:
            logger.error(f"Could not load COT summary: {e}")
            return html.Div("Error loading COT summary")

        cols = [
            {"name": "Date", "id": "Date", "type": "text"},
            {"name": "Currency", "id": "Currency", "type": "text"},
            {"name": "Open Interest", "id": "Open Interest", "type": "numeric", "format": Format(group=',')},
            {"name": "Net Non-Comm", "id": "Net Non-Comm", "type": "numeric", "format": Format(group=',')},
            {"name": "Net NC Change", "id": "Net NC Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
            {"name": "NC Long", "id": "NC Long", "type": "numeric", "format": Format(group=',')},
            {"name": "NC Short", "id": "NC Short", "type": "numeric", "format": Format(group=',')},
            {"name": "% Long of NC", "id": "% Long of NC", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed).symbol(Symbol.yes).symbol_suffix('%')},
            {"name": "% Short of NC", "id": "% Short of NC", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed).symbol(Symbol.yes).symbol_suffix('%')},
            {"name": "Net Comm", "id": "Net Comm", "type": "numeric", "format": Format(group=',')},
            {"name": "Net Comm Change", "id": "Net Comm Change", "type": "numeric", "format": Format(group=',').sign(Sign.positive)},
            {"name": "Net Small", "id": "Net Small", "type": "numeric", "format": Format(group=',')},
            {"name": "COT Index (3Yr)", "id": "COT Index (3Yr)", "type": "numeric", "format": Format(precision=1, scheme=Scheme.fixed)},
            {"name": "Flip", "id": "Flip Signal", "type": "text"},
            {"name": "Bias", "id": "Bias", "type": "text"},
        ]

        table = dash_table.DataTable(
            data=data,
            columns=cols,
            style_table={'overflowX': 'auto', 'marginBottom': '20px', 'borderRadius': '8px'},
            style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold', 'textAlign': 'center', 'border': '1px solid #7f8c8d'},
            style_cell={'backgroundColor': '#34495e', 'color': '#ecf0f1', 'border': '1px solid #7f8c8d', 'textAlign': 'center', 'padding': '5px'},
            style_data_conditional=[
                {'if': {'filter_query': '{Net NC Change} > 0', 'column_id': 'Net NC Change'}, 'color': '#2ecc71', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Net NC Change} < 0', 'column_id': 'Net NC Change'}, 'color': '#e74c3c', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Net Comm Change} > 0', 'column_id': 'Net Comm Change'}, 'color': '#2ecc71', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Net Comm Change} < 0', 'column_id': 'Net Comm Change'}, 'color': '#e74c3c', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Flip Signal} = "Bullish Flip"', 'column_id': 'Flip Signal'}, 'backgroundColor': '#1e8449', 'color': 'white', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Flip Signal} = "Bearish Flip"', 'column_id': 'Flip Signal'}, 'backgroundColor': '#c0392b', 'color': 'white', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Bias} = "Bullish"', 'column_id': 'Bias'}, 'color': '#2ecc71', 'fontWeight': 'bold'},
                {'if': {'filter_query': '{Bias} = "Bearish"', 'column_id': 'Bias'}, 'color': '#e74c3c', 'fontWeight': 'bold'}
            ],
            sort_action="native"
        )
        return html.Div([
            html.H3("COT Weekly Summary", style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '15px'}),
            table
        ])

