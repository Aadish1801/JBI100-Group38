# Compare tab: build two scenarios (A and B) from a few attributes and compare them side by side.
# Every chart is a function f(a, b, attr) -> Plotly figure: a and b = attacks of scenario A and B,
# attr = the attribute chosen under "Compare by" (only used by the bar charts).
# A is always blue, B always pink, on every chart of this tab.
# Own code. Libraries used: Dash, Plotly, pandas.

import math
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import html, dcc
from data import (df, NAMES, CATEGORY_ATTRS, FATAL, UNKNOWN, SCENARIO_COLOURS, ACTIVITY_COLOURS, DAYTIME_COLOURS,
                  categories, wilson)
from views import _layout, _geo
from pages import task_lines

A, B = "#0072B2", "#CC79A7"

# The attributes a scenario is built from (empty = any value).
FIELDS = ["species", "country_name", "income_class_2010_label", "scenario_label", "activity_macro", "age_label"]

# Ready-made comparisons, so a new user sees something meaningful straight away.
PRESETS = [
    {"name": "Leopards: India vs Iran", "by": "scenario_label",
     "A": {"species": ["leopard"], "country_name": ["India"]}, "B": {"species": ["leopard"], "country_name": ["Iran"]}},
    {"name": "Tigers: India vs Russia", "by": "activity_macro",
     "A": {"species": ["tiger"], "country_name": ["India"]}, "B": {"species": ["tiger"], "country_name": ["Russia"]}},
    {"name": "Poorer vs richer countries", "by": "activity_macro",
     "A": {"income_class_2010_label": ["low income"]}, "B": {"income_class_2010_label": ["high income"]}},
    {"name": "Child vs adult victims", "by": "species",
     "A": {"age_label": ["child"]}, "B": {"age_label": ["adult"]}},
    {"name": "Big cats vs bears", "by": "scenario_label",
     "A": {"species": ["tiger", "leopard", "lion", "jaguar", "cougar"]},
     "B": {"species": ["brown bear", "american black bear", "asiatic black bear", "sloth bear", "polar bear"]}},
    {"name": "Hunting the person vs sudden encounter", "by": "species",
     "A": {"scenario_label": ["predatory / unprovoked"]}, "B": {"scenario_label": ["sudden encounter"]}},
]


def scenario(values):
    """Attacks that match every chosen attribute (values are in FIELDS order)."""
    d = df
    for attr, chosen in zip(FIELDS, values):
        if chosen:
            d = d[d[attr].isin(chosen)]
    return d


def describe(values):
    parts = [", ".join(chosen) for chosen in values if chosen]
    return " · ".join(parts) if parts else "all attacks"


# ---------- Layout ----------
# One panel per scenario: A on the left of the charts, B on the right, each with a coloured top border.
def side_panel(side, colour):
    preset = PRESETS[0][side]
    return html.Div(className="panel", style={"borderTop": f"6px solid {colour}"}, children=[
        html.H4(f"Scenario {side}", style={"color": colour}),
        *[html.Div([html.Label(NAMES[attr]),
                    dcc.Dropdown(categories(df[attr], attr), preset.get(attr, []), multi=True, placeholder="any",
                                 id={"side": side, "attr": attr})], className="control") for attr in FIELDS],
    ])


layout = html.Div(className="compare", children=[
    side_panel("A", A),
    html.Div(className="main", children=[
        html.Div(className="page-head", children=[
            html.H2("Compare two scenarios"),
            task_lines(["T2", "T7"]),
            html.P("Build scenario A (left) and B (right), or start from an example. "
                   "Every chart shows A in blue and B in pink."),
        ]),
        html.Div(className="toolbar", children=[
            html.Div([html.Label("Start from an example"),
                      dcc.Dropdown([{"label": p["name"], "value": i} for i, p in enumerate(PRESETS)], 0, id="preset",
                                   clearable=False)], className="control"),
            html.Div([html.Label("Compare by (bar charts)"),
                      dcc.Dropdown([{"label": NAMES[a], "value": a} for a in CATEGORY_ATTRS], PRESETS[0]["by"],
                                   id="compare-by", clearable=False)], className="control"),
        ]),
        html.Div(id="evidence", className="evidence"),
        html.Div(id="compare-charts", className="charts"),
    ]),
    side_panel("B", B),
])


# ---------- Evidence strip: how many attacks each scenario is based on ----------
def evidence(a, b, name_a, name_b):
    boxes = []
    for side, part, name, colour in (("A", a, name_a, A), ("B", b, name_b, B)):
        known = (part["outcome_label"] != "Unknown").sum()
        warn = "  ⚠ fewer than 30 attacks: differences may be chance" if len(part) < 30 else ""
        boxes.append(html.Div([html.B(f"{side}: {name}"), html.Br(),
                               f"{len(part):,} attacks ({known:,} with known outcome)", html.Span(warn, className="warn")],
                              className="evidence-box", style={"borderColor": colour}))
    shared = len(a.index.intersection(b.index))
    if shared:
        boxes.append(html.Div(f"A and B share {shared:,} attacks.", className="evidence-note"))
    return boxes


# ---------- Charts ----------

# Dot + 95% interval: fatal share of A and B on one common axis. The interval shows how sure we are;
# if the two intervals do not overlap, the difference is very unlikely to be chance.
def fatal_ci(a, b, attr):
    fig = go.Figure()
    for part, name, colour in ((b, "B", B), (a, "A", A)):
        known = part[part["outcome_label"] != "Unknown"]
        k, n = (known["outcome_label"] == "fatal").sum(), len(known)
        if n == 0:
            continue
        low, high = wilson(k, n)
        fig.add_trace(go.Scatter(x=[k / n], y=[name], mode="markers+text", marker=dict(size=16, color=colour),
                                 error_x=dict(type="data", symmetric=False, array=[high - k / n], arrayminus=[k / n - low],
                                              color=colour, thickness=3, width=0),
                                 text=[f"{k / n:.0%} (n={n})"], textposition="top center", textfont=dict(color=colour),
                                 hovertemplate=f"{name}: %{{x:.0%}} fatal<br>95% CI {low:.0%}-{high:.0%}, n={n}<extra></extra>"))
    overall = (df[df["outcome_label"] != "Unknown"]["outcome_label"] == "fatal").mean()
    fig.add_vline(x=overall, line_dash="dot", line_color="#888", annotation_text=f"all attacks {overall:.0%}",
                  annotation_font_size=10, annotation_position="top")
    fig.update_xaxes(range=[0, 1.15], tickformat=".0%", gridcolor="#EEE", title="share of attacks that were fatal")
    fig.update_yaxes(range=[-0.5, 1.7])  # room for the labels above the dots
    fig = _layout(fig, 200)
    fig.update_layout(margin=dict(t=30))
    return fig


# Aligned stacked bars on a common 0–100% scale: position/length is read more accurately than the radial
# axes of a radar, and Unknown stays visible. A and B rows are directly above each other
# (superposition-like comparison); the exact differences are in the difference chart.
PROFILE = ["activity_macro", "location_label", "daytime_label", "age_label", "party_label", "scenario_label", "outcome_label"]
PROFILE_COLOURS = {"activity_macro": ACTIVITY_COLOURS, "scenario_label": SCENARIO_COLOURS, "daytime_label": DAYTIME_COLOURS}


def profile_bars(a, b, attr):
    fig = make_subplots(len(PROFILE), 1, shared_xaxes=True, vertical_spacing=0.035,
                        subplot_titles=[NAMES[p] for p in PROFILE])
    for row, p in enumerate(PROFILE, start=1):
        cats = categories(df[p], p)  # "Unknown" comes last
        colours = PROFILE_COLOURS.get(p, {})
        for i, c in enumerate(cats):
            colour = UNKNOWN if c == "Unknown" else colours.get(c, px.colors.qualitative.Set2[i % 8])
            n = [(part[p] == c).sum() for part in (b, a)]
            pct = [k / max(len(part), 1) * 100 for k, part in zip(n, (b, a))]
            fig.add_trace(go.Bar(y=["B", "A"], x=pct, orientation="h", name=c, marker_color=colour, customdata=n,
                                 showlegend=False, hovertemplate=c + ": %{x:.0f}% (n=%{customdata})<extra>%{y}</extra>"),
                          row, 1)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(range=[0, 100], ticksuffix="%", gridcolor="#EEE")
    fig.update_yaxes(tickfont=dict(size=10))
    fig.update_annotations(font_size=11, x=0, xanchor="left")
    fig = _layout(fig, 560)
    fig.update_layout(margin=dict(t=30))
    return fig


def _shares(part, attr):
    known = part[~part[attr].astype(str).str.startswith("Unknown")]
    return known[attr].value_counts(normalize=True), len(known)


def _cats(a, b, attr, top=10):
    both = df.loc[a.index.union(b.index), attr]
    return [c for c in categories(both, attr) if not str(c).startswith("Unknown")][:top]


# Grouped bars (juxtaposition): % of A and % of B in each category, next to each other.
# Shares are among attacks where the attribute is known, so A and B are comparable even if their sizes differ.
def side_by_side(a, b, attr):
    cats = _cats(a, b, attr)
    fig = go.Figure()
    for part, name, colour in ((b, "B", B), (a, "A", A)):
        share, n = _shares(part, attr)
        fig.add_trace(go.Bar(y=cats, x=[share.get(c, 0) * 100 for c in cats], orientation="h", name=f"{name} (n={n:,})",
                             marker_color=colour, hovertemplate="%{y}: %{x:.0f}%<extra>" + name + "</extra>"))
    fig.update_layout(barmode="group", legend_traceorder="reversed")
    fig.update_yaxes(categoryorder="array", categoryarray=cats[::-1])
    fig.update_xaxes(ticksuffix="%", gridcolor="#EEE", title="% of attacks (where known)")
    fig = _layout(fig, 110 + 40 * len(cats), legend=True)
    fig.update_layout(legend=dict(y=1.02, yanchor="bottom"), margin=dict(t=30))
    return fig


# Diverging bars (explicit difference): A minus B in percentage points. Bars point to the scenario that
# has more of that category. Faded bars = the difference could be chance (95% interval includes 0).
def difference(a, b, attr):
    cats = _cats(a, b, attr)
    sa, na = _shares(a, attr)
    sb, nb = _shares(b, attr)
    diffs, colours, notes = [], [], []
    for c in cats:
        pa, pb = sa.get(c, 0), sb.get(c, 0)
        se = math.sqrt(pa * (1 - pa) / max(na, 1) + pb * (1 - pb) / max(nb, 1))
        sure = abs(pa - pb) > 1.96 * se
        diffs.append((pa - pb) * 100)
        colours.append((A if pa > pb else B) if sure else "#DDDDDD")
        notes.append("" if sure else " (could be chance)")
    fig = go.Figure(go.Bar(y=cats, x=diffs, orientation="h", marker_color=colours, customdata=notes,
                           text=[f"{v:+.0f}" for v in diffs], textposition="outside",
                           hovertemplate="%{y}: %{x:+.0f} points%{customdata}<extra></extra>"))
    edge = max([abs(v) for v in diffs] + [10]) * 1.3
    fig.add_annotation(x=-edge, y=1.06, yref="paper", text="◀ more in B", showarrow=False, xanchor="left",
                       font=dict(color=B, size=11))
    fig.add_annotation(x=edge, y=1.06, yref="paper", text="more in A ▶", showarrow=False, xanchor="right",
                       font=dict(color=A, size=11))
    fig.update_yaxes(categoryorder="array", categoryarray=cats[::-1])
    fig.update_xaxes(range=[-edge, edge], zeroline=True, zerolinecolor="#555", gridcolor="#EEE",
                     title="difference A − B (percentage points)")
    fig = _layout(fig, 90 + 40 * len(cats))
    fig.update_layout(margin=dict(t=30))
    return fig


# Bubble map: one bubble per country and scenario, area = number of attacks. Where do A and B come from?
def where(a, b, attr):
    biggest = max(a["country_iso3"].value_counts().max() if len(a) else 1,
                  b["country_iso3"].value_counts().max() if len(b) else 1)
    fig = go.Figure()
    for part, name, colour in ((a, "A", A), (b, "B", B)):
        g = part.groupby("country_iso3").agg(n=("row_id", "size"), country=("country_name", "first")).reset_index()
        fig.add_trace(go.Scattergeo(locations=g["country_iso3"], text=g["country"], customdata=g["n"], name=name,
                                    marker=dict(size=45 * (g["n"] / biggest) ** 0.5, sizemin=7, color=colour, opacity=0.6,
                                                line=dict(width=1, color="white")),
                                    hovertemplate="%{text}: %{customdata} attacks<extra>" + name + "</extra>"))
    return _geo(fig, 360)


CHARTS = [
    ("How deadly?", "Dot = % fatal, line = 95% confidence interval. Dotted line = all attacks.", fatal_ci, True),
    ("Profile: what the attacks look like", "One bar per scenario for each attribute, 0-100% of its attacks. "
     "Light grey = Unknown. Hover a segment for the category, % and n.", profile_bars, False),
    ("Where?", "Bubble size = number of attacks in that country.", where, False),
    ("Side by side: {by}", "% of A and % of B in each category. Change the attribute under 'Compare by'.", side_by_side, False),
    ("The difference: {by}", "A minus B, in percentage points. Grey = the difference could be chance.", difference, False),
]
