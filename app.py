import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.express as px
import pandas as pd
import dash_bootstrap_components as dbc

# Load the data
try:
    df = pd.read_csv('cleaned_globalterrorismdb.csv', encoding='ISO-8859-1')
except Exception as e:
    print(f"Error loading CSV: {e}")
    df = pd.DataFrame()

if not df.empty:
    df['iyear'] = pd.to_numeric(df['iyear'], errors='coerce')
    df.dropna(subset=['iyear'], inplace=True)
    df['iyear'] = df['iyear'].astype(int)

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.LUX])

# Define the app layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Terrorism Trends & Conflict Dashboard", className="text-center text-primary, mb-4"), width=12)
    ]),

    dbc.Row([
        dbc.Col([
            dcc.Dropdown(
                id='region-dropdown',
                options=[{'label': i, 'value': i} for i in df['region_txt'].unique()] if not df.empty else [],
                placeholder='Select a Region'
            ),
        ], width=4),
        dbc.Col([
            dcc.Dropdown(
                id='country-dropdown',
                placeholder='Select a Country'
            ),
        ], width=4),
        dbc.Col([
            dcc.Dropdown(
                id='attack-type-dropdown',
                options=[{'label': i, 'value': i} for i in df['attacktype1_txt'].unique()] if not df.empty else [],
                placeholder='Select an Attack Type'
            ),
        ], width=4),
    ], className="mb-4"),

    dbc.Row([
        dbc.Col([
            dcc.RangeSlider(
                id='year-slider',
                min=df['iyear'].min() if not df.empty else 1970,
                max=df['iyear'].max() if not df.empty else 2017,
                value=[df['iyear'].min(), df['iyear'].max()] if not df.empty else [1970, 2017],
                marks={str(year): str(year) for year in range(df['iyear'].min(), df['iyear'].max() + 1, 5)} if not df.empty else {},
                step=1
            ),
        ], width=12)
    ], className="mb-4"),

    dcc.Loading(
        id="loading-spinner",
        type="default",
        children=html.Div(id="dashboard-content")
    )
], fluid=True)


@app.callback(
    Output('country-dropdown', 'options'),
    [Input('region-dropdown', 'value')])
def update_country_dropdown(selected_region):
    if not selected_region:
        return []
    if df.empty:
        return []
    return [{'label': i, 'value': i} for i in df[df['region_txt'] == selected_region]['country_txt'].unique()]


@app.callback(
    Output('dashboard-content', 'children'),
    [Input('year-slider', 'value'),
     Input('region-dropdown', 'value'),
     Input('country-dropdown', 'value'),
     Input('attack-type-dropdown', 'value')]
)
def update_dashboard(selected_years, selected_region, selected_country, selected_attack_type):
    if df.empty:
        return []

    filtered_df = df[(df['iyear'] >= selected_years[0]) & (df['iyear'] <= selected_years[1])]

    if selected_region:
        filtered_df = filtered_df[filtered_df['region_txt'] == selected_region]
    if selected_country:
        filtered_df = filtered_df[filtered_df['country_txt'] == selected_country]
    if selected_attack_type:
        filtered_df = filtered_df[filtered_df['attacktype1_txt'] == selected_attack_type]

    if filtered_df.empty:
        return [dbc.Alert("No data to display for the selected filters.", color="warning")]

    # KPI Cards
    total_attacks = [dbc.CardHeader("Total Attacks"), dbc.CardBody(f"{len(filtered_df):,}")]
    total_killed = [dbc.CardHeader("Total Killed"), dbc.CardBody(f"{int(filtered_df['nkill'].sum()):,}")]
    total_wounded = [dbc.CardHeader("Total Wounded"), dbc.CardBody(f"{int(filtered_df['nwound'].sum()):,}")]
    affected_countries = [dbc.CardHeader("Affected Countries"), dbc.CardBody(f"{filtered_df['country_txt'].nunique()}")]

    # World Map
    map_df = filtered_df.dropna(subset=['latitude', 'longitude'])
    map_fig = px.scatter_mapbox(map_df, lat="latitude", lon="longitude",
                                hover_name="city", hover_data=["provstate", "country_txt", "nkill"],
                                size="nkill", color="nkill",
                                color_continuous_scale=px.colors.sequential.Plasma, size_max=15, zoom=1, height=600)
    map_fig.update_layout(mapbox_style="open-street-map")
    map_fig.update_layout(margin={"r":0,"t":0,"l":0,"b":0})

    # Yearly Attacks
    yearly_attacks_df = filtered_df['iyear'].value_counts().sort_index().reset_index()
    yearly_attacks_df.columns = ['Year', 'Number of Attacks']
    yearly_attacks_fig = px.line(yearly_attacks_df, x='Year', y='Number of Attacks', title='Yearly Attacks')

    # Yearly Casualties
    yearly_casualties_df = filtered_df.groupby('iyear')[['nkill', 'nwound']].sum().reset_index()
    yearly_casualties_fig = px.line(yearly_casualties_df, x='iyear', y=['nkill', 'nwound'], title='Yearly Casualties')

    # Attack Types
    attack_types_df = filtered_df['attacktype1_txt'].value_counts().reset_index()
    attack_types_df.columns = ['Attack Type', 'Number of Attacks']
    attack_types_fig = px.bar(attack_types_df, x='Attack Type', y='Number of Attacks', title='Attack Types')

    # Target Types
    target_types_df = filtered_df['targtype1_txt'].value_counts().reset_index()
    target_types_df.columns = ['Target Type', 'Number of Attacks']
    target_types_fig = px.pie(target_types_df, names='Target Type', values='Number of Attacks', title='Target Types')

    # Top 10 Groups
    top_groups_df = filtered_df['gname'].value_counts().nlargest(10).reset_index()
    top_groups_df.columns = ['Group', 'Number of Attacks']
    top_groups_fig = px.bar(top_groups_df, x='Group', y='Number of Attacks', title='Top 10 Terrorist Groups')

    dashboard_content = [
        dbc.Row([
            dbc.Col(dbc.Card(total_attacks, color="primary", inverse=True), width=3),
            dbc.Col(dbc.Card(total_killed, color="danger", inverse=True), width=3),
            dbc.Col(dbc.Card(total_wounded, color="warning", inverse=True), width=3),
            dbc.Col(dbc.Card(affected_countries, color="info", inverse=True), width=3)
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=map_fig), width=12),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=yearly_attacks_fig), width=6),
            dbc.Col(dcc.Graph(figure=yearly_casualties_fig), width=6),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=attack_types_fig), width=6),
            dbc.Col(dcc.Graph(figure=target_types_fig), width=6),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=top_groups_fig), width=12),
        ]),
    ]

    return dashboard_content


if __name__ == '__main__':
    app.run(debug=True)