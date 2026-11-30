# Investigate tab: attacks against country context (forest, farmland, internet, rural population, ...).
# One row = one country in one year. Context values are for the WHOLE country in that year,
# not the conditions at the place of the attack. Attacks with a year range have no context and are left out.
# Every chart is a function f(g, ...) -> Plotly figure, where g = the country-year table below.
# Own code. Libraries used: Dash, Plotly, pandas.

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import html, dcc
from data import df, country_year, SELECT, FATAL, FATAL_SCALE, ORDER, INCOME_COLOURS
from views import _layout, _geo
from pages import task_lines

INDICATORS = {
    "forest_area_pct": "Forest area (% of land)",
    "agricultural_land_pct": "Farmland (% of land)",
    "rural_population_pct": "Rural population (% of people)",
    "population_density": "Population density (people per km²)",
    "internet_users_pct": "Internet users (% of people)",
    "co2_per_capita_wdi": "CO₂ per person (tonnes)",
}
MEASURES = {"n": "Reported attacks", "fatal_share": "Share of attacks that were fatal"}
INCOMES = ORDER["income_class_2010_label"]
NAME = df.groupby("country_iso3")["country_name"].first()


def country_years(species):
    """Attacks per country and exact year (optionally for some species only), joined with the context values."""
    d = df[~df["year_is_range"]]
    if species:
        d = d[d["species"].isin(species)]
    g = d.assign(fatal=d["outcome_label"] == "fatal", known=d["outcome_label"] != "Unknown").groupby(
        ["country_iso3", "year_start"]).agg(n=("row_id", "size"), fatal=("fatal", "sum"), known=("known", "sum")).reset_index()
    g = g.rename(columns={"year_start": "year"}).merge(
        country_year[["country_iso3", "year", "decade", "income_class", *INDICATORS]], on=["country_iso3", "year"])
    g["fatal_share"] = g["fatal"] / g["known"].where(g["known"] > 0)
    g["country"] = g["country_iso3"].map(NAME)
    g["decade_label"] = g["decade"].astype(str) + "s"
    return g


# ---------- Layout ----------
def control(label, component):
    return html.Div([html.Label(label), component], className="control")


layout = html.Div(className="explore", children=[
    html.Div(className="panel", children=[
        html.H4("Attacks by"),
        control("Species", dcc.Dropdown(sorted(df["species"].unique()), [], multi=True, id="i-species", placeholder="all species")),
        html.H4("Context"),
        control("Country context (x-axis)", dcc.Dropdown([{"label": v, "value": k} for k, v in INDICATORS.items()],
                                                         "forest_area_pct", id="i-x", clearable=False)),
        control("Attack measure (y-axis)", dcc.Dropdown([{"label": v, "value": k} for k, v in MEASURES.items()],
                                                        "n", id="i-y", clearable=False)),
        html.H4("Country or animal?"),
        control("Leave out this species", dcc.Dropdown(sorted(df["species"].unique()), "tiger", id="i-leave", clearable=False)),
        html.H4("Selection"),
        html.Div(id="i-selection-text", className="selection-text"),
        html.Button("Clear selection", id="i-clear", className="secondary"),
    ]),
    html.Div(className="main", children=[
        html.Div(className="page-head", children=[
            html.H2("Investigate country context"),
            task_lines(["T4"]),
            html.P("Do attacks go together with how much forest, farmland or rural population a country has? "
                   "Each dot is one country in one year. Context values describe the whole country, "
                   "not the place of the attack, and a link here is not a cause."),
            html.P(id="i-summary", className="summary"),
        ]),
        html.Div(id="i-charts", className="charts"),
    ]),
])


# ---------- Charts ----------

# Scatter, one small panel per decade: x = country context, y = attacks (log scale) or fatal share.
# Dot = one country in one year, colour = income class (ordinal: orange = poorer, purple = richer).
# Drag a box over dots to select those countries; the other charts follow.
def scatter(g, x, y, chosen):
    g = g.dropna(subset=[x, y])
    fig = px.scatter(g, x=x, y=y, facet_col="decade_label", color="income_class", size="n", size_max=18,
                     color_discrete_map=INCOME_COLOURS, category_orders={"income_class": INCOMES,
                                                                         "decade_label": sorted(g["decade_label"].unique())},
                     hover_name="country", custom_data=["country_iso3", "year", "n"], log_y=(y == "n"),
                     labels={x: INDICATORS[x], y: MEASURES[y], "income_class": "", "decade_label": "decade"})
    fig.update_traces(marker_sizemin=4, hovertemplate="%{hovertext} %{customdata[1]}<br>%{x:.1f} · %{customdata[2]} attacks<extra></extra>")
    if chosen:
        fig.for_each_trace(lambda t: t.update(marker_opacity=[1 if c in chosen else 0.12 for c in t.customdata[:, 0]]))
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_xaxes(gridcolor="#EEE", title_text="")
    fig.update_yaxes(gridcolor="#EEE")
    fig = _layout(fig, 360, legend=True)
    fig.update_layout(dragmode="select", margin=dict(t=30, b=60),
                      legend=dict(y=-0.25), annotations=list(fig.layout.annotations) + [dict(
                          text=INDICATORS[x], x=0.5, y=-0.17, xref="paper", yref="paper", showarrow=False)])
    return fig


# Choropleth: the chosen context value per country (average over its years with attacks).
# Selected countries get a dark outline. Click a country to select it.
def context_map(g, x, chosen):
    m = g.dropna(subset=[x]).groupby("country_iso3").agg(v=(x, "mean"), n=("n", "sum")).reset_index()
    m["country"] = m["country_iso3"].map(NAME)
    fig = go.Figure(go.Choropleth(
        locations=m["country_iso3"], z=m["v"], text=m["country"], customdata=m["n"], colorscale="YlGnBu",
        marker_line_color=["#111" if c in chosen else "white" for c in m["country_iso3"]],
        marker_line_width=[2.5 if c in chosen else 0.5 for c in m["country_iso3"]],
        colorbar=dict(title="", thickness=10, len=0.6),
        hovertemplate="%{text}: %{z:.1f}<br>%{customdata} attacks with context<extra></extra>"))
    fig = _geo(fig, 340)
    fig.update_layout(showlegend=False)
    return fig


# Slopegraph: fatal share per income class with all species (left) and without one species (right).
# A steep line means that this species explains much of the pattern: is it the country, or the animal?
def slope(leave):
    k = df[df["outcome_label"] != "Unknown"]
    fig = go.Figure()
    for income in INCOMES:
        a = k[k["income_class_2010_label"] == income]
        b = a[a["species"] != leave]
        pa, pb = (a["outcome_label"] == "fatal").mean(), (b["outcome_label"] == "fatal").mean()
        fig.add_trace(go.Scatter(x=["all species", f"without {leave}"], y=[pa, pb], mode="lines+markers+text",
                                 name=income, line=dict(color=INCOME_COLOURS[income], width=3), marker=dict(size=10),
                                 text=[f"{pa:.0%} ", f" {pb:.0%} {income.replace(' income', '')}"], textposition=["middle left", "middle right"],
                                 customdata=[len(a), len(b)],
                                 hovertemplate=income + ": %{y:.0%} fatal (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(tickformat=".0%", gridcolor="#EEE", rangemode="tozero", title="share fatal")
    fig.update_xaxes(range=[-0.5, 1.8])
    return _layout(fig, 340)


# Parallel coordinates: every country-year as one line across all context values and the attack measures.
# Shows which context values go together. Blue lines = selected countries; otherwise colour = fatal share.
# Drag along an axis to filter the lines inside this chart.
def parallel(g, chosen):
    g = g.dropna(subset=[*INDICATORS, "fatal_share"])
    short = {"forest_area_pct": "forest", "agricultural_land_pct": "farmland", "rural_population_pct": "rural",
             "population_density": "density", "internet_users_pct": "internet", "co2_per_capita_wdi": "CO₂"}
    dims = [dict(label=short[c], values=g[c]) for c in INDICATORS]
    dims += [dict(label="attacks", values=g["n"]), dict(label="fatal", values=g["fatal_share"], tickformat=".0%")]
    if chosen:
        line = dict(color=g["country_iso3"].isin(chosen).astype(int), colorscale=[[0, "#E3E3E3"], [1, SELECT]])
    else:
        line = dict(color=g["fatal_share"], colorscale=FATAL_SCALE, cmin=0, cmax=1)
    fig = go.Figure(go.Parcoords(line=line, dimensions=dims, labelfont=dict(size=11), tickfont=dict(size=9)))
    fig = _layout(fig, 340)
    fig.update_layout(margin=dict(l=50, r=50, t=40, b=20))
    return fig, len(g)


# Two small charts above each other with the same years: attacks per year (bars) and the context value (line),
# for one country. Two separate y-axes would invite false comparisons, so they get separate panels.
def country_detail(g, x, chosen):
    pick = g[g["country_iso3"].isin(chosen)]
    if pick.empty:  # nothing selected, or the selected countries have no attacks of these species
        pick = g
    iso = pick.groupby("country_iso3")["n"].sum().idxmax()
    c = g[g["country_iso3"] == iso].sort_values("year")
    fig = make_subplots(2, 1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.55, 0.45])
    fig.add_trace(go.Bar(x=c["year"], y=c["n"], marker_color=FATAL, hovertemplate="%{x}: %{y} attacks<extra></extra>"), 1, 1)
    fig.add_trace(go.Scatter(x=c["year"], y=c[x], mode="lines+markers", line=dict(color="#2C7FB8"),
                             hovertemplate="%{x}: %{y:.1f}<extra></extra>"), 2, 1)
    fig.update_yaxes(title_text="attacks", row=1, col=1, gridcolor="#EEE")
    fig.update_yaxes(title_text=INDICATORS[x].split(" (")[0], row=2, col=1, gridcolor="#EEE")
    fig.update_xaxes(gridcolor="#EEE")
    return _layout(fig, 340), NAME[iso]
