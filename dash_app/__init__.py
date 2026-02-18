import dash
from dash import html, dcc
from dash.dependencies import Input, Output
from .zone_summary import layout as zone_summary_layout, register_callbacks as zone_summary_callbacks
from .homepage import layout as homepage_layout, register_callbacks as homepage_callbacks
from .cot_page import layout as cot_layout, register_callbacks as cot_callbacks
from .csi_page import layout as csi_layout, register_callbacks as csi_callbacks
from .pulse_page import layout as pulse_layout, register_callbacks as pulse_callbacks
from .pulse_charts_page import layout as pulse_charts_layout, register_callbacks as pulse_charts_callbacks
from .investogenie_pulse_page import layout as investogenie_pulse_layout, register_callbacks as investogenie_pulse_callbacks
from .endogenous_page import layout as endogenous_layout, register_callbacks as endogenous_callbacks
from .exogenous_page import layout as exogenous_layout, register_callbacks as exogenous_callbacks

def init_dash(server):
    dash_app = dash.Dash(
        __name__,
        server=server,
        url_base_pathname='/dashboard/',
        suppress_callback_exceptions=True
    )
    
    # Navigation layout
    nav_layout = html.Div([
        html.Div([
            html.H1("Forex Trading Dashboard", style={'textAlign': 'center', 'color': '#2c3e50'}),
            html.Div([
                dcc.Link('Home', href='/dashboard/', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Zone Summary', href='/dashboard/zone-summary', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('COT Analysis', href='/dashboard/cot', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('CSI Analysis', href='/dashboard/csi', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Pulse Analysis', href='/dashboard/pulse', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Pulse Charts', href='/dashboard/pulse-charts', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Investogenie Pulse', href='/dashboard/investogenie-pulse', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Endogenous Factors', href='/dashboard/endogenous', style={'margin': '10px', 'color': '#3498db'}),
                dcc.Link('Exogenous Factors', href='/dashboard/exogenous', style={'margin': '10px', 'color': '#3498db'}),
            ], style={'textAlign': 'center', 'marginBottom': '20px'}),
            html.Hr()
        ], style={'backgroundColor': '#ecf0f1', 'padding': '10px'})
    ])
    
    # Main content area
    content_layout = html.Div(id='page-content')
    
    # Complete layout with location component
    dash_app.layout = html.Div([
        dcc.Location(id='_pages_location', refresh=False),
        nav_layout,
        content_layout
    ])
    
    # Callback to update page content based on URL
    @dash_app.callback(
        Output('page-content', 'children'),
        Input('_pages_location', 'pathname')
    )
    def display_page(pathname):
        if pathname == '/dashboard/' or pathname == '/dashboard':
            return homepage_layout
        elif pathname == '/dashboard/zone-summary':
            return zone_summary_layout()
        elif pathname == '/dashboard/cot':
            return cot_layout()
        elif pathname == '/dashboard/csi':
            return csi_layout()
        elif pathname == '/dashboard/pulse':
            return pulse_layout()
        elif pathname == '/dashboard/pulse-charts':
            return pulse_charts_layout()
        elif pathname == '/dashboard/investogenie-pulse':
            return investogenie_pulse_layout()
        elif pathname == '/dashboard/endogenous':
            return endogenous_layout()
        elif pathname == '/dashboard/exogenous':
            return exogenous_layout()
        else:
            return html.Div([
                html.H1('404 - Page Not Found'),
                html.P('The page you are looking for does not exist.')
            ])
    
    # Register callbacks for all pages
    zone_summary_callbacks(dash_app)
    homepage_callbacks(dash_app)
    cot_callbacks(dash_app)
    csi_callbacks(dash_app)
    pulse_callbacks(dash_app)
    pulse_charts_callbacks(dash_app)
    investogenie_pulse_callbacks(dash_app)
    endogenous_callbacks(dash_app)
    exogenous_callbacks(dash_app)
    
    return dash_app