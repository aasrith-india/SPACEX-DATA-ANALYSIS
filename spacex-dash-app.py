# spacex_dash_app.py
import pandas as pd
import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import plotly.express as px

# Read the SpaceX data into pandas dataframe
spacex_df = pd.read_csv("spacex_launch_dash.csv")

# Quick check: print unique launch site strings (run once to inspect)
print("Unique Launch Site values:", spacex_df['Launch Site'].unique())

max_payload = spacex_df['Payload Mass (kg)'].max()
min_payload = spacex_df['Payload Mass (kg)'].min()

# Create a dash application
app = dash.Dash(__name__)

# Build dropdown options from actual dataframe values (ensures exact match)
site_options = [{'label': 'All Sites', 'value': 'ALL'}]
for site in sorted(spacex_df['Launch Site'].unique()):
    site_options.append({'label': site, 'value': site})

# Create an app layout
app.layout = html.Div(children=[
    html.H1('SpaceX Launch Records Dashboard',
            style={'textAlign': 'center', 'color': '#503D36', 'font-size': 40}),

    # TASK 1: Dropdown for Launch Site selection (built from dataframe)
    dcc.Dropdown(
        id='site-dropdown',
        options=site_options,
        value='ALL',
        placeholder='Select a Launch Site',
        searchable=True
    ),
    html.Br(),

    # TASK 2: Pie chart
    html.Div(dcc.Graph(id='success-pie-chart')),
    html.Br(),

    html.P("Payload range (Kg):"),
    # TASK 3: RangeSlider to select payload range (use actual min/max)
    dcc.RangeSlider(
        id='payload-slider',
        min=int(min_payload),
        max=int(max_payload),
        step=100,
        value=[int(min_payload), int(max_payload)],
        marks={
            int(min_payload): str(int(min_payload)),
            int(max_payload): str(int(max_payload))
        }
    ),
    html.Br(),

    # TASK 4: Scatter chart
    html.Div(dcc.Graph(id='success-payload-scatter-chart')),
])


# TASK 2 callback: update pie chart based on dropdown selection
@app.callback(
    Output('success-pie-chart', 'figure'),
    Input('site-dropdown', 'value')
)
def update_success_pie(entered_site):
    # Debug log (visible in terminal)
    print("DEBUG: update_success_pie entered_site =", entered_site)

    # If ALL: show total successful launches by site (class == 1)
    if str(entered_site).upper() == 'ALL':
        success_counts = (
            spacex_df[spacex_df['class'] == 1]['Launch Site']
            .value_counts()
            .reset_index()
        )
        success_counts.columns = ['Launch Site', 'Success Count']
        if success_counts.empty:
            return px.pie(names=['No successes'], values=[1], title='No successful launches found')
        fig = px.pie(success_counts, names='Launch Site', values='Success Count',
                     title='Total Successful Launches by Site')
        return fig

    # Specific site: filter using exact string (dropdown built from df ensures match)
    site_data = spacex_df[spacex_df['Launch Site'] == entered_site]
    print("DEBUG: rows for site:", entered_site, site_data.shape[0])

    if site_data.empty:
        return px.pie(names=['No data for site'], values=[1], title=f'No data for {entered_site}')

    counts = site_data['class'].value_counts().reindex([1, 0], fill_value=0).reset_index()
    counts.columns = ['class', 'count']
    counts['Outcome'] = counts['class'].map({1: 'Success', 0: 'Failure'})

    fig = px.pie(counts, names='Outcome', values='count',
                 title=f'Success vs Failure for {entered_site}',
                 color='Outcome',
                 color_discrete_map={'Success': 'green', 'Failure': 'red'})
    return fig


# TASK 4 callback: update scatter chart based on dropdown and payload slider
@app.callback(
    Output('success-payload-scatter-chart', 'figure'),
    [Input('site-dropdown', 'value'),
     Input('payload-slider', 'value')]
)
def update_scatter(entered_site, payload_range):
    print("DEBUG: update_scatter entered_site =", entered_site, "payload_range =", payload_range)

    # Unpack payload_range safely
    try:
        low, high = payload_range
    except Exception:
        low, high = min_payload, max_payload

    # Filter by payload range
    mask = (spacex_df['Payload Mass (kg)'] >= low) & (spacex_df['Payload Mass (kg)'] <= high)
    filtered_df = spacex_df[mask]

    # Filter by site if not ALL
    if entered_site is not None and str(entered_site).upper() != 'ALL':
        filtered_df = filtered_df[filtered_df['Launch Site'] == entered_site]

    print("DEBUG: filtered_df rows after filters:", filtered_df.shape[0])

    if filtered_df.empty:
        return px.scatter(title='No data available for the selected site / payload range')

    fig = px.scatter(filtered_df,
                     x='Payload Mass (kg)',
                     y='class',
                     color='Booster Version Category',
                     hover_data=['Launch Site', 'Payload Mass (kg)', 'class'],
                     title=('Payload vs Outcome for All Sites' if str(entered_site).upper() == 'ALL'
                            else f'Payload vs Outcome for {entered_site}'))

    fig.update_yaxes(tickmode='array', tickvals=[0, 1], ticktext=['Failure', 'Success'])
    fig.update_traces(marker=dict(size=10), selector=dict(mode='markers'))
    fig.update_layout(legend_title_text='Booster Version Category')

    return fig


# Run the app
if __name__ == '__main__':
    app.run()
