import dash
from dash import html, dcc, Output, Input, State
import pandas as pd
import plotly.graph_objs as go
import os
from dotenv import load_dotenv
import logging
from datetime import datetime
import pytz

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

# List of 8 major currencies
CURRENCIES = ['USD', 'EUR', 'JPY', 'GBP', 'AUD', 'CAD', 'CHF', 'NZD']
TIMEFRAMES = [
    {"label": "1h", "value": "1h"},
    {"label": "4h", "value": "4h"},
    {"label": "1D", "value": "1day"}
]
DEFAULT_TIMEFRAME = "1day"
# Configurable: how many recent points to show in the chart
# Remove DEFAULT_HISTORY_LIMIT and always fetch all available data for the selected timeframe

# TradingView-style color mapping for currencies
CURRENCY_COLORS = {
    'USD': '#1f77b4',  # Blue
    'EUR': '#ff7f0e',  # Orange
    'JPY': '#2ca02c',  # Green
    'GBP': '#d62728',  # Red
    'AUD': '#9467bd',  # Purple
    'CAD': '#8c564b',  # Brown
    'CHF': '#e377c2',  # Pink
    'NZD': '#7f7f7f',  # Grey
}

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

def fetch_csi_data(timeframe: str) -> pd.DataFrame:
    """
    Fetch CSI data from Supabase for the given timeframe.
    Returns DataFrame with columns: currency, csi_timestamp, timeframe, strength
    """
    if not init_supabase():
        logger.error("Failed to initialize Supabase")
        return pd.DataFrame()
    try:
        logger.info(f"Fetching ALL CSI data for timeframe={timeframe}")
        result = supabase.table('csi_data') \
            .select('currency,csi_timestamp,timeframe,strength') \
            .eq('timeframe', timeframe) \
            .order('csi_timestamp', desc=True) \
            .execute()
        data = result.data
        if not data or len(data) < 10:
            logger.warning(f"Not enough CSI data for {timeframe} (need at least 10, got {len(data) if data else 0})")
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df['csi_timestamp'] = pd.to_datetime(df['csi_timestamp'])
        df['strength'] = pd.to_numeric(df['strength'], errors='coerce')
        # Sort so X-axis is right=latest, left=oldest
        df = df.sort_values(by='csi_timestamp', ascending=True)
        return df
    except Exception as e:
        logger.error(f"Error fetching CSI data: {e}")
        return pd.DataFrame()

def pivot_csi_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pivot CSI data to have timestamp as index and each currency as a column.
    Forward-fill missing values so all lines are continuous.
    """
    if df.empty:
        return pd.DataFrame()
    pivot = df.pivot_table(index='csi_timestamp', columns='currency', values='strength')
    pivot = pivot.reindex(columns=CURRENCIES)  # Ensure consistent order
    pivot = pivot.ffill()  # Forward-fill missing values for continuous lines
    return pivot

def make_conditional_cell(value):
    try:
        val = float(value)
    except Exception:
        return {}
    if val <= 10:
        return {'backgroundColor': '#ffcccc'}  # light red
    elif val >= 90:
        return {'backgroundColor': '#ccffcc'}  # light green
    return {}

def make_compact_csi_table(df: pd.DataFrame, timeframe: str) -> html.Div:
    """
    Create a compact table showing the last 5 CSI intervals for the selected timeframe.
    Columns: Time, Interval, USD, EUR, GBP, CAD, JPY, CHF, AUD, NZD
    Conditional formatting: ≤10 red, ≥90 green
    """
    if df.empty:
        return html.Div("No recent CSI data available", style={"textAlign": "center", "marginTop": "20px"})

    # Filter for the last 5 unique timestamps for the selected timeframe
    df = df[df['timeframe'] == timeframe]
    latest_times = df['csi_timestamp'].drop_duplicates().sort_values(ascending=False).head(5)
    df_recent = df[df['csi_timestamp'].isin(latest_times)]
    # Pivot to wide format: one row per timestamp, columns for each currency
    table_df = df_recent.pivot(index='csi_timestamp', columns='currency', values='strength')
    table_df = table_df.reindex(columns=CURRENCIES)
    table_df = table_df.sort_index(ascending=False)
    # Add interval column
    table_df['Interval'] = timeframe
    # Format time in local timezone if possible
    try:
        local_tz = pytz.timezone('Asia/Karachi')
        table_df['Time'] = [pd.to_datetime(ts).tz_localize('UTC').tz_convert(local_tz).strftime('%Y-%m-%d %H:%M') for ts in table_df.index]
    except Exception:
        table_df['Time'] = [pd.to_datetime(ts).strftime('%Y-%m-%d %H:%M UTC') for ts in table_df.index]
    # Reorder columns
    table_df = table_df[['Time', 'Interval'] + CURRENCIES]
    # Build table rows
    table_rows = []
    for _, row in table_df.iterrows():
        cells = [html.Td(row['Time']), html.Td(row['Interval'])]
        for cur in CURRENCIES:
            style = make_conditional_cell(row[cur])
            val = f"{row[cur]:.2f}" if pd.notna(row[cur]) else ""
            cells.append(html.Td(val, style=style))
        table_rows.append(html.Tr(cells))
    # Build table header
    header = [html.Th("Time"), html.Th("Interval")] + [html.Th(cur) for cur in CURRENCIES]
    table = html.Table([
        html.Thead(html.Tr(header)),
        html.Tbody(table_rows)
    ], style={
        'width': '100%',
        'fontSize': '12px',
        'marginTop': '10px',
        'borderCollapse': 'collapse',
        'textAlign': 'center',
    })
    return html.Div([
        html.H5("Recent CSI Intervals", style={"marginTop": "20px", "marginBottom": "5px"}),
        table
    ])

def get_current_scores(pivot_df: pd.DataFrame) -> pd.DataFrame:
    """
    Get current currency scores for the table display.
    Applies conditional formatting for ≤10 (red) and ≥90 (green).
    """
    if pivot_df.empty:
        return pd.DataFrame()
    latest_timestamp = pivot_df.index[-1]
    current_scores = []
    for currency in CURRENCIES:
        if currency in pivot_df.columns:
            score = pivot_df[currency].iloc[-1]
            if pd.notna(score):
                style = make_conditional_cell(score)
                current_scores.append({
                    'Currency': currency,
                    'Strength': f"{score:.2f}",
                    'Color': CURRENCY_COLORS.get(currency, '#000000'),
                    'Style': style
                })
    current_scores.sort(key=lambda x: float(x['Strength']), reverse=True)
    return pd.DataFrame(current_scores)

def make_scores_table(current_scores_df: pd.DataFrame) -> html.Div:
    """
    Create a table showing current currency scores with conditional formatting.
    """
    if current_scores_df.empty:
        return html.Div("No current data available", style={"textAlign": "center", "marginTop": "20px"})
    table_rows = []
    for _, row in current_scores_df.iterrows():
        currency = row['Currency']
        strength = row['Strength']
        color = row['Color']
        style = row.get('Style', {})
        table_rows.append(
            html.Tr([
                html.Td(currency, style={"fontWeight": "bold", "color": color, "textAlign": "left"}),
                html.Td(strength, style={"textAlign": "right", "fontWeight": "bold", **style})
            ])
        )
    table = html.Table([
        html.Thead([
            html.Tr([
                html.Th("Currency", style={"textAlign": "left", "padding": "8px"}),
                html.Th("Current Strength", style={"textAlign": "right", "padding": "8px"})
            ])
        ]),
        html.Tbody(table_rows)
    ], style={
        'fontSize': '13px',
        'marginTop': '10px',
        'borderCollapse': 'collapse',
        'tableLayout': 'auto',
        'width': 'auto',
        'marginLeft': '0',
        'marginRight': '0',
        'maxWidth': '400px',
    })
    return table

def make_csi_chart(pivot_df: pd.DataFrame) -> dcc.Graph:
    """
    Create a TradingView-style interactive Plotly multi-line chart for CSI data.
    Shows only the most recent 30 points for clarity.
    X-axis is a continuous datetime axis (normal time series chart).
    dragmode: 'pan' by default, user can use modebar to switch.
    """
    if len(pivot_df) > 30:
        pivot_df = pivot_df.tail(30)
    if pivot_df.empty:
        return dcc.Graph(
            figure=go.Figure(layout=go.Layout(
                title="No data available",
                xaxis_title="Datetime",
                yaxis_title="CSI Strength",
                height=500
            )),
            config={"displayModeBar": False}
        )
    fig = go.Figure()
    for level in [0, 25, 50, 75, 100]:
        fig.add_hline(
            y=level,
            line_dash="dot",
            line_color="lightgray",
            opacity=0.5,
            annotation_text=f"{level}",
            annotation_position="left"
        )
    for currency in CURRENCIES:
        if currency not in pivot_df.columns:
            continue
        fig.add_trace(go.Scatter(
            x=pivot_df.index,
            y=pivot_df[currency],
            mode='lines',
            name=currency,
            line=dict(color=CURRENCY_COLORS.get(currency, '#000000'), width=2),
            hovertemplate=f"<b>{currency}</b><br>Date: %{{x|%Y-%m-%d %H:%M}}<br>Strength: %{{y:.2f}}<extra></extra>",
            connectgaps=True
        ))
    fig.update_layout(
        title="Currency Strength Index (CSI)",
        xaxis_title="",
        yaxis_title="Strength",
        yaxis=dict(
            range=[-10, 110],
            gridcolor="lightgray",
            zeroline=False,
            showgrid=True
        ),
        xaxis=dict(
            gridcolor="lightgray",
            zeroline=False,
            showgrid=True,
            tickformat='%Y-%m-%d %H:%M',
            tickangle=45,
            tickfont=dict(size=10)
        ),
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02,
            font=dict(size=12),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="lightgray",
            borderwidth=1
        ),
        margin=dict(l=40, r=120, t=60, b=80),
        height=500,
        font=dict(family="'Segoe UI', 'Roboto', 'Arial', sans-serif", size=12),
        plot_bgcolor="white",
        paper_bgcolor="white",
        hovermode="x unified",
        dragmode='pan',  # Default to pan
        showlegend=True
    )
    return dcc.Graph(
        figure=fig,
        config={
            "displayModeBar": True,
            "scrollZoom": True,
            "doubleClick": "reset"
            # Do not remove pan2d/zoom2d from modeBarButtonsToRemove
        }
    )

def layout():
    return html.Div([
        dcc.Store(id="csi-dragmode-store", data="pan"),  # Can be removed if not used elsewhere
        html.H3("Currency Strength Index (CSI)", style={"marginTop": "10px"}),
        html.Div([
            dcc.RadioItems(
                id="csi-timeframe-radio",
                options=TIMEFRAMES,
                value=DEFAULT_TIMEFRAME,
                labelStyle={"display": "inline-block", "marginRight": "15px"},
                style={"marginBottom": "10px"}
            ),
            html.Button("Load Data", id="csi-load-btn", n_clicks=0, style={"marginLeft": "20px"})
        ], style={"marginBottom": "10px"}),
        html.Div(id="csi-chart-container"),
        html.Div(id="csi-table-container"),
        html.Div(id="csi-compact-table-container")
    ], style={"maxWidth": "1100px", "margin": "auto"})

# Remove pan/zoom button callbacks and dragmode store logic from register_callbacks

def register_callbacks(app):
    @app.callback(
        [Output("csi-chart-container", "children"),
         Output("csi-table-container", "children"),
         Output("csi-compact-table-container", "children")],
        [Input("csi-load-btn", "n_clicks")],
        [State("csi-timeframe-radio", "value")],
        prevent_initial_call=True
    )
    def update_csi_chart_and_table(n_clicks, timeframe):
        logger.info(f"Loading CSI chart and table for timeframe: {timeframe}")
        df = fetch_csi_data(timeframe)
        pivot_df = pivot_csi_data(df)
        current_scores_df = get_current_scores(pivot_df)
        chart = make_csi_chart(pivot_df)  # dragmode defaults to 'pan'
        scores_table = make_scores_table(current_scores_df)
        compact_table = make_compact_csi_table(df, timeframe)
        return chart, scores_table, compact_table 