# Human–Carnivore Conflict Explorer: main Dash app (layout + callbacks).
# Own code. Libraries used: Dash, Plotly, pandas.
# Run from the project folder:  python src/app/app.py   then open http://127.0.0.1:8050
#
# Explore tab = seven pages in story order (pages.py), each with 4-6 linked charts (views.py).
# Clicking a chart adds attribute = value to the selection (clicking the same value again removes it);
# all charts update. The selection is kept when changing page and cleared only with "Clear selection".

from dash import Dash, html, dcc, Input, Output, State, ALL, ctx, no_update
from data import df, NAMES, CATEGORY_ATTRS, filter_data, selected_mask
from pages import PAGES, task_lines
import views
import compare
import investigate

COUNTRY = df.groupby("country_iso3")["country_name"].first().to_dict()  # IND -> India, for the selection text
FONTS = "https://fonts.googleapis.com/css2?family=Fraunces:wght@600&family=Inter:wght@400;600&display=swap"
app = Dash(__name__, title="Wild Encounters", external_stylesheets=[FONTS])

options = [{"label": NAMES[a], "value": a} for a in CATEGORY_ATTRS]


def control(label, component):
    return html.Div([html.Label(label), component], className="control")


explore = html.Div(className="explore", children=[
    # ----- left: filters (apply to every page) -----
    html.Div(className="panel left", children=[
        html.H4("Filter"),
        control("Species", dcc.Dropdown(sorted(df["species"].unique()), [], multi=True, id="f-species",
                                        placeholder="all species")),
        control("Region", dcc.Dropdown(sorted(df["macro-area"].unique()), [], multi=True, id="f-region",
                                       placeholder="all regions")),
        control("Years (records with a year range must fit inside)",
                dcc.RangeSlider(1950, 2019, 1, value=[1950, 2019], id="f-years",
                                marks={y: str(y) for y in range(1950, 2020, 20)}, tooltip={"placement": "bottom"})),
        html.Div(id="matrix-controls", children=[
            html.H4("Matrix (this page)"),
            control("Rows", dcc.Dropdown(options, "species", id="m-rows", clearable=False)),
            control("Columns", dcc.Dropdown(options, "scenario_label", id="m-cols", clearable=False)),
        ]),
        html.H4("Selection"),
        html.Div(id="selection-text", className="selection-text"),
        html.Button("Clear selection", id="clear", className="secondary"),
    ]),
    # ----- main: page buttons, page question, charts -----
    html.Div(className="main", children=[
        html.Div([html.Button([html.Span(str(i + 1), className="dot"), html.Span(p["title"])],
                              id={"type": "page", "i": i}, className="page-button") for i, p in enumerate(PAGES)],
                 className="page-buttons"),
        html.Div(className="page-head", children=[html.H2(id="page-title"), html.Div(id="page-tasks"), html.P(id="page-intro"),
                                                  html.P(id="page-summary", className="summary")]),
        html.Div(id="charts", className="charts"),
    ]),
])

app.layout = html.Div([
    html.Header([
        html.H1("Wild Encounters"),
        html.P("When does a carnivore attack turn deadly? 5,467 reported attacks on people by 12 large carnivore "
               "species, 1950–2019 (Bombieri et al. 2023). Counts are reported attacks, not risk; "
               "patterns are associations, not causes."),
    ]),
    dcc.Store(id="page", data=0),
    dcc.Store(id="selection", data={}),
    dcc.Store(id="i-selection", data=[]),
    dcc.Tabs(id="tabs", value="explore", className="tabs", children=[
        dcc.Tab(label="Explore", value="explore", children=explore),
        dcc.Tab(label="Compare scenarios", value="compare", children=compare.layout),
        dcc.Tab(label="Investigate context", value="investigate", children=investigate.layout),
    ]),
])


# ---------- Page buttons: change page, keep the selection ----------
@app.callback(Output("page", "data"), Input({"type": "page", "i": ALL}, "n_clicks"), prevent_initial_call=True)
def pick_page(_):
    if not ctx.triggered[0]["value"]:
        return no_update
    return ctx.triggered_id["i"]


# ---------- A click on any chart -> added to the selection (same value again = removed) ----------
@app.callback(Output("selection", "data"),
              Input({"type": "chart", "key": ALL}, "clickData"), Input("clear", "n_clicks"),
              State("m-rows", "value"), State("m-cols", "value"), State("selection", "data"), prevent_initial_call=True)
def select(_, __, rows, cols, current):
    if ctx.triggered_id == "clear":
        return {}
    value = ctx.triggered[0]["value"]
    if not value:
        return no_update
    clicked = views.click_to_selection(ctx.triggered_id["key"], value["points"][0], rows, cols)
    if not clicked:
        return no_update
    current = current or {}
    if all(current.get(a) == v for a, v in clicked.items()):  # clicked the same again -> remove it
        return {a: v for a, v in current.items() if a not in clicked}
    return {**current, **clicked}


# ---------- Page + filters + selection -> all charts of the page ----------
@app.callback(Output("charts", "children"), Output("page-title", "children"), Output("page-intro", "children"),
              Output("page-tasks", "children"), Output("page-summary", "children"), Output("selection-text", "children"),
              Output({"type": "page", "i": ALL}, "className"), Output("matrix-controls", "style"),
              Input("page", "data"), Input("f-species", "value"), Input("f-region", "value"), Input("f-years", "value"),
              Input("m-rows", "value"), Input("m-cols", "value"), Input("selection", "data"))
def render(page, species, regions, years, rows, cols, selection):
    p = PAGES[page]
    d = filter_data(species, regions, years)
    selection = selection or {}

    cards = []
    for key, title, caption, wide in p["charts"]:
        make = getattr(views, key)
        try:
            fig = make(d, selection, rows, cols) if key == "matrix" else make(d, selection)
        except Exception as e:  # one chart failing should not break the whole page
            print(f"chart {key} failed: {e!r}")
            fig = views.empty_figure()
        cards.append(html.Div(className="card wide" if wide else "card", children=[
            html.H3(title), html.P(caption, className="caption"),
            dcc.Graph(id={"type": "chart", "key": key}, figure=fig, config={"displayModeBar": False}),
        ]))

    n_sel = int(selected_mask(d, selection).sum())
    summary = f"{len(d):,} attacks after filters" + (f" · {n_sel:,} selected" if selection else "")
    if selection and n_sel == 0:
        summary = "0 attacks match this selection - click a value again to remove it, or Clear selection"
    shown = [("Country", COUNTRY.get(v, v)) if a == "country_iso3" else (NAMES.get(a, a), v) for a, v in selection.items()]
    text = (", ".join(f"{a} = {v}" for a, v in shown) if selection
            else "Nothing selected. Click a bar, dot, square or country.")
    classes = ["page-button active" if i == page else "page-button" for i in range(len(PAGES))]
    has_matrix = any(c[0] == "matrix" for c in p["charts"])
    return (cards, f"{page + 1}. {p['title']}", p["intro"], task_lines(p["tasks"]), summary, text, classes,
            {} if has_matrix else {"display": "none"})


# ---------- Compare tab: an example fills in both scenarios ----------
@app.callback(Output({"side": "A", "attr": ALL}, "value"), Output({"side": "B", "attr": ALL}, "value"),
              Output("compare-by", "value"), Input("preset", "value"), prevent_initial_call=True)
def pick_preset(i):
    p = compare.PRESETS[i]
    return ([p["A"].get(a, []) for a in compare.FIELDS], [p["B"].get(a, []) for a in compare.FIELDS], p["by"])


# ---------- Compare tab: scenarios A and B -> evidence strip + charts ----------
@app.callback(Output("evidence", "children"), Output("compare-charts", "children"),
              Input({"side": "A", "attr": ALL}, "value"), Input({"side": "B", "attr": ALL}, "value"),
              Input("compare-by", "value"))
def render_compare(values_a, values_b, attr):
    a, b = compare.scenario(values_a), compare.scenario(values_b)
    cards = []
    for title, caption, make, wide in compare.CHARTS:
        cards.append(html.Div(className="card wide" if wide else "card", children=[
            html.H3(title.replace("{by}", NAMES[attr].lower())), html.P(caption, className="caption"),
            dcc.Graph(figure=make(a, b, attr), config={"displayModeBar": False}),
        ]))
    return compare.evidence(a, b, compare.describe(values_a), compare.describe(values_b)), cards


# ---------- Investigate tab: a box on the scatter or a click on the map -> selected countries ----------
@app.callback(Output("i-selection", "data"),
              Input({"type": "inv", "key": ALL}, "selectedData"), Input({"type": "inv", "key": ALL}, "clickData"),
              Input("i-clear", "n_clicks"), prevent_initial_call=True)
def investigate_select(_, __, ___):
    if ctx.triggered_id == "i-clear":
        return []
    value = ctx.triggered[0]["value"]
    if not value or ctx.triggered_id["key"] not in ("scatter", "map"):
        return no_update
    if ctx.triggered_id["key"] == "map":
        return [value["points"][0]["location"]]
    return sorted({p["customdata"][0] for p in value["points"]})


# ---------- Investigate tab: species, context, selection -> all charts ----------
@app.callback(Output("i-charts", "children"), Output("i-summary", "children"), Output("i-selection-text", "children"),
              Input("i-species", "value"), Input("i-x", "value"), Input("i-y", "value"), Input("i-leave", "value"),
              Input("i-selection", "data"))
def render_investigate(species, x, y, leave, chosen):
    g = investigate.country_years(species)
    parallel, n_lines = investigate.parallel(g, chosen)
    detail, country = investigate.country_detail(g, x, chosen)
    charts = [
        ("scatter", "Country context and attacks, per decade", "Dot = one country in one year, size = attacks, "
         "colour = income class. Drag a box over dots to select those countries.", investigate.scatter(g, x, y, chosen), True),
        ("map", f"{investigate.INDICATORS[x]}, per country", "Average over the years with attacks. Click a country to select it.",
         investigate.context_map(g, x, chosen), False),
        ("slope", "Is it the country, or the animal?", f"Share of attacks that were fatal, per country income class, "
         f"with and without {leave}. A steep line = {leave} explains much of the difference.", investigate.slope(leave), False),
        ("parallel", "All context values together", f"One line = one country in one year ({n_lines} with every value known). "
         "Forest, farmland, rural, internet in %; density = people per km²; CO₂ = tonnes per person. "
         "Drag along an axis to filter.", parallel, True),
        ("detail", f"{country}: attacks and {investigate.INDICATORS[x].split(' (')[0].lower()} per year",
         "The selected country with most attacks (or the country with most attacks overall).", detail, True),
    ]
    cards = [html.Div(className="card wide" if wide else "card", children=[
        html.H3(title), html.P(caption, className="caption"),
        dcc.Graph(id={"type": "inv", "key": key}, figure=fig, config={"displayModeBar": False}),
    ]) for key, title, caption, fig, wide in charts]
    has_x = g[x].notna()
    summary = (f"{len(g):,} country-years with {g['n'].sum():,} attacks (exact year only); "
               f"{has_x.sum():,} of them have a value for {investigate.INDICATORS[x].split(' (')[0].lower()}.")
    text = ", ".join(investigate.NAME[c] for c in chosen) if chosen else "Nothing selected. Drag a box on the scatter or click a country."
    return cards, summary, text


if __name__ == "__main__":
    app.run(debug=True)
