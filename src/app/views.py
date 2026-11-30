# All charts of the Explore pages. Every chart is a function f(d, selection) -> Plotly figure, where
# d = filtered attacks and selection = {attribute: value} from clicks on the same page.
# A short comment above each chart explains why this chart type and encoding were chosen.
# Own code. Libraries used: Plotly (graph_objects, express), pandas, numpy.

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from data import (NAMES, MONTHS, SELECT, BASE, UNKNOWN, FATAL, FATAL_SCALE, FAMILY_COLOURS, FAMILY_NAMES,
                  SPECIES_FAMILY, SCENARIO_COLOURS, ACTIVITY_COLOURS, DAYTIME_COLOURS, INCOME_COLOURS, ORDER,
                  categories, selected_mask, wilson)

FONT = dict(family="Inter, Segoe UI, sans-serif", size=12, color="#333")


def _layout(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), font=FONT, showlegend=legend,
                      plot_bgcolor="white", paper_bgcolor="white",
                      legend=dict(orientation="h", y=-0.12, x=0, font=dict(size=11)))
    return fig


def empty_figure(text="No attacks match this selection"):
    """Blank chart with a grey message, used when there is nothing to show."""
    fig = go.Figure()
    fig.add_annotation(text=text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(size=13, color="#999"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _layout(fig, 260)


def _rgba(hex_colour, alpha):
    h = hex_colour.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def _geo(fig, height=380):
    fig.update_geos(projection_type="natural earth", showcountries=True, countrycolor="#DDD", showframe=False,
                    showland=True, landcolor="#F7F7F7", showcoastlines=False, lataxis_range=[-50, 80])
    return _layout(fig, height, legend=True)


def _country_names(d):
    return d.groupby("country_iso3")["country_name"].first()


# =====================================================================================================
# Page 1 - Who attacks, and why?
# =====================================================================================================

# Bar chart: species is nominal and the count is the key quantity -> length on a common scale.
# Colour = animal family (the same family colours on every page). The selected species is solid, others faded.
def species_bars(d, selection):
    part = d[selected_mask(d, selection, ignore=["species"])]
    order = list(d["species"].value_counts().index[::-1])
    counts = part["species"].value_counts().reindex(order, fill_value=0)
    chosen = selection.get("species")
    fig = go.Figure()
    if len(part) < len(d):  # another selection is active: show all attacks as a light background bar
        fig.add_trace(go.Bar(y=order, x=d["species"].value_counts().reindex(order), orientation="h",
                             marker_color="#EEEEEE", hoverinfo="skip"))
    fig.add_trace(go.Bar(y=order, x=counts, orientation="h",
                         marker=dict(color=[FAMILY_COLOURS[SPECIES_FAMILY[s]] for s in order],
                                     opacity=[1 if not chosen or s == chosen else 0.3 for s in order]),
                         customdata=[FAMILY_NAMES[SPECIES_FAMILY[s]] for s in order],
                         hovertemplate="%{y} (%{customdata}): %{x} attacks<extra></extra>"))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title="reported attacks", gridcolor="#EEE")
    return _layout(fig, 360)


# Sankey: family -> reason for the attack -> outcome. Band width = number of attacks, so the reader can
# follow how each family splits over reasons and how each reason ends. Unknown stays visible (grey).
def sankey(d, selection):
    part = d[selected_mask(d, selection)]
    outcome_names = {"fatal": "died", "injury": "injured", "Unknown": "outcome unknown"}
    outcome_colours = {"fatal": FATAL, "injury": "#E8C9A0", "Unknown": UNKNOWN}
    # Three columns of nodes; only categories that occur in the data get a node.
    columns = [("Family", [f for f in FAMILY_COLOURS if f in set(part["Family"])]),
               ("scenario_label", [s for s in SCENARIO_COLOURS if s in set(part["scenario_label"])]),
               ("outcome_label", [o for o in outcome_colours if o in set(part["outcome_label"])])]
    index, labels, colours, xs, ys = {}, [], [], [], []
    for x, (col, cats) in zip([0.01, 0.5, 0.99], columns):
        totals = part[col].value_counts().reindex(cats)
        share = totals / totals.sum() * 0.85
        gap = 0.15 / max(len(cats) - 1, 1)
        centres = (share.cumsum() - share / 2 + gap * np.arange(len(cats))).clip(0.01, 0.99)
        for c in cats:  # fixed vertical order, so the story reads top to bottom
            index[(col, c)] = len(labels)
            labels.append(FAMILY_NAMES.get(c, outcome_names.get(c, c)) if col != "scenario_label" else c)
            colours.append({**FAMILY_COLOURS, **SCENARIO_COLOURS, **outcome_colours}[c] if col != "scenario_label"
                           else SCENARIO_COLOURS[c])
            xs.append(x)
            ys.append(centres[c])

    a = part.groupby(["Family", "scenario_label"]).size().reset_index(name="n")
    b = part.groupby(["scenario_label", "outcome_label"]).size().reset_index(name="n")
    source = [index[("Family", f)] for f in a["Family"]] + [index[("scenario_label", s)] for s in b["scenario_label"]]
    target = [index[("scenario_label", s)] for s in a["scenario_label"]] + [index[("outcome_label", o)] for o in b["outcome_label"]]
    link_colours = ([_rgba(SCENARIO_COLOURS[s], 0.45) for s in a["scenario_label"]]
                    + [_rgba({"fatal": FATAL, "injury": "#C9A36B", "Unknown": "#BBBBBB"}[o], 0.35) for o in b["outcome_label"]])
    fig = go.Figure(go.Sankey(
        arrangement="fixed",
        node=dict(label=labels, color=colours, pad=10, thickness=14, line=dict(width=0), x=xs, y=ys),
        link=dict(source=source, target=target, value=list(a["n"]) + list(b["n"]), color=link_colours,
                  hovertemplate="%{source.label} → %{target.label}: %{value} attacks<extra></extra>")))
    return _layout(fig, 420)


# Circumstance matrix: two categorical attributes (the user picks them on page 1).
# Square AREA = number of attacks, COLOUR = fatal share (sequential). Grey outline = all filtered attacks,
# filled square = the selected part. Cells with < 20 known outcomes are grey (share too uncertain).
def matrix(d, selection, rows, cols):
    sel = selected_mask(d, selection)
    d = d.assign(_sel=sel, _fatal=d["outcome_label"] == "fatal", _known=d["outcome_label"] != "Unknown")
    g = d.groupby([rows, cols]).agg(n=("_sel", "size"), n_sel=("_sel", "sum")).reset_index()
    s = d[d["_sel"]].groupby([rows, cols]).agg(fatal=("_fatal", "sum"), known=("_known", "sum")).reset_index()
    g = g.merge(s, on=[rows, cols], how="left").fillna({"fatal": 0, "known": 0})
    g["share"] = g["fatal"] / g["known"].where(g["known"] > 0)
    g["share_txt"] = [f"{p:.0%} of {int(k)}" if k > 0 else "no known outcome" for p, k in zip(g["share"], g["known"])]
    size = lambda n: 42 * (n / g["n"].max()) ** 0.5

    fig = go.Figure(go.Scatter(x=g[cols], y=g[rows], mode="markers", customdata=g[["n"]].values,
                               hovertemplate="<b>%{y}</b> × <b>%{x}</b><br>%{customdata[0]} attacks<extra>click to select</extra>",
                               marker=dict(symbol="square-open", size=size(g["n"]).clip(lower=6), color="#9E9E9E", line=dict(width=1))))
    inner = g[g["n_sel"] > 0]
    for part, coloured in ((inner[inner["known"] >= 20], True), (inner[inner["known"] < 20], False)):
        marker = dict(symbol="square", size=size(part["n_sel"]).clip(lower=4), line=dict(width=0))
        if coloured:
            marker.update(color=part["share"], colorscale=FATAL_SCALE, cmin=0, cmax=1,
                          colorbar=dict(title="fatal<br>share", tickformat=".0%", len=0.7, thickness=10))
        else:
            marker.update(color=UNKNOWN)
        fig.add_trace(go.Scatter(x=part[cols], y=part[rows], mode="markers", marker=marker,
                                 customdata=part[["n", "n_sel", "share_txt"]].values,
                                 hovertemplate="<b>%{y}</b> × <b>%{x}</b><br>attacks: %{customdata[0]}, selected: "
                                               "%{customdata[1]}<br>fatal: %{customdata[2]}<extra></extra>"))
    fig.update_xaxes(categoryorder="array", categoryarray=categories(d[cols], cols), tickangle=-30, gridcolor="#F2F2F2")
    fig.update_yaxes(categoryorder="array", categoryarray=categories(d[rows], rows)[::-1], gridcolor="#F2F2F2")
    return _layout(fig, max(340, 150 + 30 * d[rows].nunique()))


# Radar: a profile over five yes/no questions, each axis = % of attacks (where known).
# The shape of the selection is compared with the shape of all filtered attacks (grey).
AXES = [("predatory", "scenario_label", "predatory / unprovoked"), ("sudden<br>encounter", "scenario_label", "sudden encounter"),
        ("fatal", "outcome_label", "fatal"), ("child<br>victim", "age_label", "child"),
        ("victim was<br>working", "activity_macro", "work/subsistence")]


def _profile(d):
    values = []
    for _, col, val in AXES:
        known = d[d[col] != "Unknown"]
        values.append((known[col] == val).mean() * 100 if len(known) else 0)
    return values + values[:1]


def _radar(groups):
    theta = [a[0] for a in AXES] + [AXES[0][0]]
    fig = go.Figure()
    for name, part, colour in groups:
        fig.add_trace(go.Scatterpolar(r=_profile(part), theta=theta, fill="toself", name=f"{name} (n={len(part):,})",
                                      line=dict(color=colour, width=2), fillcolor=_rgba(colour, 0.2),
                                      hovertemplate="%{theta}: %{r:.0f}%<extra>" + name + "</extra>"))
    fig.update_polars(radialaxis=dict(range=[0, 100], tickvals=[50, 100], ticksuffix="%", tickfont=dict(size=9, color="#999"),
                                      gridcolor="#E5E5E5", angle=90),
                      angularaxis=dict(rotation=90, gridcolor="#E5E5E5"), bgcolor="white")
    fig = _layout(fig, 360, legend=True)
    fig.update_layout(margin=dict(l=50, r=50, t=20, b=20))
    return fig


def radar_profile(d, selection):
    groups = [("all filtered attacks", d, "#9E9E9E")]
    if selection:
        groups.append(("your selection", d[selected_mask(d, selection)], SELECT))
    return _radar(groups)


# =====================================================================================================
# Page 2 - When does an attack turn deadly?
# =====================================================================================================

# Waffle: 100 squares = 100 attacks, red = died. A share becomes countable people ("32 of 100"),
# which is easier to grasp for a new reader than a percentage axis.
def waffle(d, selection):
    sel = selected_mask(d, selection)
    groups = [("your selection", d[sel]), ("all other attacks", d[~sel])] if selection else [("all filtered attacks", d)]
    fig = make_subplots(1, len(groups), subplot_titles=[g[0] for g in groups], horizontal_spacing=0.1)
    for col, (_, part) in enumerate(groups, start=1):
        known = part[part["outcome_label"] != "Unknown"]
        fatal = round((known["outcome_label"] == "fatal").mean() * 100) if len(known) else 0
        i = np.arange(100)
        fig.add_trace(go.Scatter(x=i % 10, y=i // 10, mode="markers", hoverinfo="skip",
                                 marker=dict(symbol="square", size=17, color=[FATAL if j < fatal else "#F2DCC2" for j in i])),
                      1, col)
        note = f"<b>{fatal} of 100</b> died<br><span style='font-size:11px;color:#888'>based on {len(known):,} attacks with known outcome</span>"
        fig.add_annotation(text=note, x=4.5, y=-1.9, showarrow=False, font=dict(size=15, color=FATAL),
                           xref=f"x{col if col > 1 else ''}", yref=f"y{col if col > 1 else ''}")
        fig.update_yaxes(scaleanchor=f"x{col if col > 1 else ''}", row=1, col=col)
    fig.update_xaxes(visible=False, range=[-0.8, 9.8])
    fig.update_yaxes(visible=False, range=[-3.2, 9.8])
    fig = _layout(fig, 360)
    fig.update_layout(margin=dict(t=30))
    return fig


# Dot + interval: the fatal share per category with its 95% confidence interval and n.
# Position on a common scale is the most accurate channel; the interval shows how much evidence there is.
# The dashed line is the overall fatal share, so categories above / below it stand out.
def fatal_dots(d, selection, attr, min_n=10):
    part = d[selected_mask(d, selection, ignore=[attr])]
    known = part[(part["outcome_label"] != "Unknown") & (part[attr] != "Unknown")]
    if known.empty:
        return empty_figure()
    g = known.groupby(attr)["outcome_label"].agg(k=lambda s: (s == "fatal").sum(), n="size").reset_index()
    g = g[g["n"] >= min_n].copy()
    g["p"] = g["k"] / g["n"]
    g["low"] = [wilson(k, n)[0] for k, n in zip(g["k"], g["n"])]
    g["high"] = [wilson(k, n)[1] for k, n in zip(g["k"], g["n"])]
    g = g.sort_values("p")
    chosen = selection.get(attr)
    colours = [SELECT if c == chosen else FATAL for c in g[attr]]
    fig = go.Figure(go.Scatter(
        x=g["p"], y=g[attr], mode="markers+text", marker=dict(size=11, color=colours),
        error_x=dict(type="data", symmetric=False, array=g["high"] - g["p"], arrayminus=g["p"] - g["low"],
                     color="#BBBBBB", thickness=2, width=0),
        text=[f"  n={n}" for n in g["n"]], textposition="middle right", textfont=dict(size=10, color="#999"),
        customdata=g[["low", "high", "n"]].values,
        hovertemplate="%{y}: %{x:.0%} fatal<br>95% CI %{customdata[0]:.0%}-%{customdata[1]:.0%}, n=%{customdata[2]}<extra></extra>"))
    overall = (known["outcome_label"] == "fatal").mean() if len(known) else 0
    fig.add_vline(x=overall, line_dash="dot", line_color="#888",
                  annotation_text=f"overall {overall:.0%}", annotation_font_size=10, annotation_position="top")
    fig.update_xaxes(range=[0, 1.12], tickformat=".0%", gridcolor="#EEE", title="share of attacks that were fatal")
    fig = _layout(fig, max(220, 90 + 30 * len(g)))
    fig.update_layout(margin=dict(t=30))
    return fig


def fatal_scenario(d, selection):
    return fatal_dots(d, selection, "scenario_label")


def fatal_species(d, selection):
    return fatal_dots(d, selection, "species")


def fatal_daytime(d, selection):
    return fatal_dots(d, selection, "daytime_label")


# Choropleth of the fatal share per country (same red scale as everywhere else).
# Countries with fewer than 10 known outcomes are grey: their share would be noise.
def fatal_map(d, selection):
    part = d[selected_mask(d, selection, ignore=["country_iso3"])]
    known = part[part["outcome_label"] != "Unknown"]
    if known.empty:
        return empty_figure()
    g = known.groupby("country_iso3")["outcome_label"].agg(k=lambda s: (s == "fatal").sum(), n="size")
    g["p"] = g["k"] / g["n"]
    names = _country_names(d)
    ok, few = g[g["n"] >= 10], g[g["n"] < 10]
    fig = go.Figure()
    fig.add_trace(go.Choropleth(locations=few.index, z=[0] * len(few), colorscale=[[0, "#E6E6E6"], [1, "#E6E6E6"]],
                                showscale=False, text=names[few.index], customdata=few["n"],
                                hovertemplate="%{text}: only %{customdata} known outcomes<extra></extra>", name="too few cases"))
    fig.add_trace(go.Choropleth(locations=ok.index, z=ok["p"], zmin=0, zmax=1, colorscale=FATAL_SCALE,
                                text=names[ok.index], customdata=ok["n"], marker_line_color="white",
                                colorbar=dict(title="fatal<br>share", tickformat=".0%", thickness=10, len=0.6),
                                hovertemplate="%{text}: %{z:.0%} fatal (n=%{customdata})<extra></extra>"))
    fig = _geo(fig)
    fig.update_layout(showlegend=False)
    return fig


# =====================================================================================================
# Page 3 - Where do attacks happen?
# =====================================================================================================

# Choropleth of reported attacks per country. Colour uses a log scale because India alone has more than
# half of all records; on a linear scale every other country would look empty.
def count_map(d, selection):
    part = d[selected_mask(d, selection, ignore=["country_iso3"])]
    counts = part["country_iso3"].value_counts()
    names = _country_names(d)
    chosen = selection.get("country_iso3")
    fig = go.Figure(go.Choropleth(
        locations=counts.index, z=np.log10(counts.values), text=names[counts.index], customdata=counts.values,
        colorscale="Blues", zmin=0, zmax=np.log10(max(counts.max(), 10)),
        marker_line_color=["#222" if c == chosen else "white" for c in counts.index],
        marker_line_width=[2 if c == chosen else 0.5 for c in counts.index],
        colorbar=dict(title="attacks", tickvals=[0, 1, 2, 3], ticktext=["1", "10", "100", "1000"], thickness=10, len=0.6),
        hovertemplate="%{text}: %{customdata} attacks<extra></extra>"))
    fig = _geo(fig)
    fig.update_layout(showlegend=False)
    return fig


# Point map: every attack with coordinates, colour = animal family. Filled dot = point location,
# open circle = area centre (approximate). Attacks without coordinates are NOT placed on a fake point.
def point_map(d, selection):
    sel = selected_mask(d, selection)
    pts = d[d["coord_precision"] != "none"]
    fig = go.Figure()
    if selection:
        other = pts[~sel[pts.index]]
        fig.add_trace(go.Scattergeo(lat=other["lat"], lon=other["lon"], mode="markers", name="not selected",
                                    customdata=other["country_iso3"], hoverinfo="skip",
                                    marker=dict(size=3, color="#CCCCCC", opacity=0.5)))
        pts = pts[sel[pts.index]]
    for family, colour in FAMILY_COLOURS.items():
        for approx in (False, True):
            p = pts[(pts["Family"] == family) & ((pts["coord_precision"] == "area_centroid") == approx)]
            fig.add_trace(go.Scattergeo(
                lat=p["lat"], lon=p["lon"], mode="markers", customdata=p["country_iso3"], text=p["species"],
                name=FAMILY_NAMES[family] + (" (area centre)" if approx else ""), showlegend=not approx,
                hovertemplate="%{text}<extra>" + ("area centre" if approx else "exact point") + "</extra>",
                marker=dict(size=8 if approx else 4, color=colour, symbol="circle-open" if approx else "circle",
                            line=dict(width=1.2, color=colour), opacity=0.8)))
    return _geo(fig)


# Categorical choropleth: the most common attack reason (or activity) per country, using the same colours
# as on page 1. Only countries with at least 5 attacks where the value is known are coloured.
def _top_category_map(d, selection, attr, colours):
    part = d[selected_mask(d, selection, ignore=["country_iso3"])]
    known = part[part[attr] != "Unknown"]
    g = known.groupby("country_iso3")[attr].agg(top=lambda s: s.value_counts().index[0],
                                                 share=lambda s: s.value_counts(normalize=True).iloc[0], n="size")
    g = g[g["n"] >= 5].reset_index()
    g["country"] = g["country_iso3"].map(_country_names(d))
    g["share_txt"] = (g["share"] * 100).round().astype(int).astype(str) + "% of " + g["n"].astype(str)
    fig = px.choropleth(g, locations="country_iso3", color="top", color_discrete_map=colours,
                        category_orders={"top": [c for c in colours if c in set(g["top"])]},
                        hover_name="country", custom_data=["share_txt"])
    fig.update_traces(hovertemplate="%{hovertext}: %{customdata[0]} attacks<extra></extra>",
                      marker_line_color="white")
    fig = _geo(fig)
    fig.update_layout(legend_title_text="")
    return fig


def top_scenario_map(d, selection):
    return _top_category_map(d, selection, "scenario_label", SCENARIO_COLOURS)


def region_species_matrix(d, selection):
    return matrix(d, selection, "macro-area", "species")


# Radar per country for one species: does the same animal behave the same everywhere?
# Uses the selected species (default: the species with attacks in most countries).
def country_radar(d, selection):
    species = selection.get("species") or d.groupby("species")["country_iso3"].nunique().idxmax()
    part = d[d["species"] == species]
    top = part["country_name"].value_counts()
    top = top[top >= 15].index[:3]
    colours = ["#D55E00", "#0072B2", "#009E73"]
    return _radar([(f"{species}, {c}", part[part["country_name"] == c], colours[i]) for i, c in enumerate(top)])


# =====================================================================================================
# Page 4 - What were people doing?
# =====================================================================================================

# Marimekko: column WIDTH = attacks per income class, segment HEIGHT = share of each activity.
# Shows at once how many attacks each group has and what the victims were doing.
def marimekko(d, selection):
    part = d[selected_mask(d, selection, ignore=["income_class_2010_label", "activity_macro"])]
    part = part[part["activity_macro"] != "Unknown"]
    order = [c for c in ["low income", "lower-middle income", "upper-middle income", "high income"]
             if c in set(part["income_class_2010_label"])]
    counts = part["income_class_2010_label"].value_counts().reindex(order)
    share = pd.crosstab(part["income_class_2010_label"], part["activity_macro"], normalize="index").reindex(order) * 100
    widths = counts / counts.sum() * 100
    lefts = widths.cumsum() - widths
    fig = go.Figure()
    for activity, colour in ACTIVITY_COLOURS.items():
        if activity not in share:
            continue
        fig.add_trace(go.Bar(x=lefts + widths / 2, y=share[activity], width=widths * 0.98, name=activity,
                             marker=dict(color=colour, line=dict(width=0)),
                             customdata=[[inc, activity] for inc in order],
                             text=[f"{v:.0f}%" if v >= 8 else "" for v in share[activity]], textposition="inside",
                             insidetextfont=dict(color="white"),
                             hovertemplate="%{customdata[0]}: %{y:.0f}% " + activity + "<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(tickvals=lefts + widths / 2, range=[0, 100],
                     ticktext=[f"<b>{c.replace(' income', '')}</b><br>{n:,} attacks" for c, n in counts.items()])
    fig.update_yaxes(ticksuffix="%", range=[0, 100], gridcolor="#EEE")
    return _layout(fig, 380, legend=True)


# Bars with a baseline tick: bar = % of the (selected) attacks in each category, black tick = % of all
# filtered attacks. Over- and under-represented categories pop out. Unknown stays visible (grey).
def category_bars(d, selection, attr, top=12):
    part = d[selected_mask(d, selection, ignore=[attr])]
    cats = categories(part[attr] if len(part) else d[attr], attr)  # the selection's own top categories
    cats = [c for c in cats if not str(c).startswith("Unknown")][:top] + [c for c in cats if str(c).startswith("Unknown")]
    share = part[attr].value_counts(normalize=True) * 100
    n = part[attr].value_counts()
    chosen = selection.get(attr)
    colours = [UNKNOWN if str(c).startswith("Unknown") else (SELECT if not chosen or c == chosen else "#A9C6DE") for c in cats]
    fig = go.Figure(go.Bar(y=cats, x=[share.get(c, 0) for c in cats], orientation="h", marker_color=colours,
                           customdata=[n.get(c, 0) for c in cats],
                           hovertemplate="%{y}: %{x:.1f}% (n=%{customdata})<extra></extra>"))
    if len(part) < len(d):
        base = d[attr].value_counts(normalize=True) * 100
        fig.add_trace(go.Scatter(y=cats, x=[base.get(c, 0) for c in cats], mode="markers", name="all filtered",
                                 marker=dict(symbol="line-ns", size=14, line=dict(width=3, color="#222")),
                                 hovertemplate="%{y}: %{x:.1f}% of all filtered<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=cats[::-1])
    fig.update_xaxes(ticksuffix="%", gridcolor="#EEE")
    return _layout(fig, 70 + 24 * len(cats))


def activity_bars(d, selection):
    return category_bars(d, selection, "activity")


def activity_species_matrix(d, selection):
    return matrix(d, selection, "activity_macro", "species")


def top_activity_map(d, selection):
    return _top_category_map(d, selection, "activity_macro", ACTIVITY_COLOURS)


# =====================================================================================================
# Page 5 - Who are the victims?
# =====================================================================================================

# Sunburst: victim age -> species -> activity, read from the centre out. Opens zoomed in on children
# (click the centre to zoom out). Colour = animal family, as on the other pages.
def sunburst(d, selection):
    part = d[selected_mask(d, selection, ignore=["age_label", "species"])]
    part = part[part["age_label"] != "Unknown"]
    g = part.groupby(["age_label", "species", "Family", "activity_macro"]).size().reset_index(name="n")
    fig = px.sunburst(g, path=["age_label", "species", "activity_macro"], values="n", color="Family",
                      color_discrete_map={**FAMILY_COLOURS, "(?)": "#E8E2D9"})
    fig.update_traces(level="child" if "child" in set(g["age_label"]) else None, insidetextorientation="radial",
                      hovertemplate="%{label}: %{value} attacks<extra></extra>", marker=dict(line=dict(color="white", width=1.5)))
    return _layout(fig, 420)


# Lollipop: % of victims that were children, per species (only where age is known, n >= 10).
# Sorted, so the ranking reads top to bottom; colour = family.
def child_share(d, selection):
    part = d[selected_mask(d, selection, ignore=["species"])]
    known = part[part["age_label"] != "Unknown"]
    g = known.groupby("species")["age_label"].agg(p=lambda s: (s == "child").mean() * 100, n="size")
    g = g[g["n"] >= 10].sort_values("p")
    chosen = selection.get("species")
    colours = [FAMILY_COLOURS[SPECIES_FAMILY[s]] for s in g.index]
    fig = go.Figure(go.Bar(y=g.index, x=g["p"], orientation="h", width=0.12, marker_color=colours, hoverinfo="skip"))
    fig.add_trace(go.Scatter(y=g.index, x=g["p"], mode="markers+text", customdata=g["n"],
                             marker=dict(size=12, color=colours, line=dict(width=2, color=[SELECT if s == chosen else "white" for s in g.index])),
                             text=[f"  {p:.0f}%" for p in g["p"]], textposition="middle right", textfont=dict(size=11),
                             hovertemplate="%{y}: %{x:.0f}% children (n=%{customdata})<extra></extra>"))
    fig.update_xaxes(range=[0, 110], ticksuffix="%", gridcolor="#EEE", title="share of victims who were children")
    return _layout(fig, max(260, 60 + 28 * len(g)))


def party_bars(d, selection):
    return category_bars(d, selection, "party_label")


# Choropleth of the share of child victims per country (orange = the colour of "child" on this page).
def child_map(d, selection):
    part = d[selected_mask(d, selection, ignore=["country_iso3"])]
    known = part[part["age_label"] != "Unknown"]
    g = known.groupby("country_iso3")["age_label"].agg(p=lambda s: (s == "child").mean(), n="size")
    g = g[g["n"] >= 10]
    names = _country_names(d)
    fig = go.Figure(go.Choropleth(locations=g.index, z=g["p"], zmin=0, zmax=1, text=names[g.index], customdata=g["n"],
                                  colorscale=[[0, "#FFF5E6"], [1, "#B35C00"]], marker_line_color="white",
                                  colorbar=dict(title="children", tickformat=".0%", thickness=10, len=0.6),
                                  hovertemplate="%{text}: %{z:.0%} children (n=%{customdata})<extra></extra>"))
    fig = _geo(fig)
    fig.update_layout(showlegend=False)
    return fig


# =====================================================================================================
# Page 6 - When do attacks happen?
# =====================================================================================================

# Rose chart: month is cyclic (December is next to January), so a circle keeps neighbours together.
# Petal length = % of attacks in that month; grey petals = all filtered attacks when something is selected.
def month_rose(d, selection):
    part = d[selected_mask(d, selection, ignore=["month_name"])]
    base = d["month_name"].value_counts(normalize=True) * 100
    share = part["month_name"].value_counts(normalize=True) * 100
    chosen = selection.get("month_name")
    fig = go.Figure()
    if len(part) < len(d):
        fig.add_trace(go.Barpolar(theta=MONTHS, r=[base.get(m, 0) for m in MONTHS], marker_color=BASE, opacity=0.5,
                                  hovertemplate="%{theta}: %{r:.1f}%<extra>all filtered</extra>"))
    fig.add_trace(go.Barpolar(theta=MONTHS, r=[share.get(m, 0) for m in MONTHS],
                              marker_color=[SELECT if not chosen or m == chosen else "#A9C6DE" for m in MONTHS],
                              width=0.6 if len(part) < len(d) else 0.9,
                              hovertemplate="%{theta}: %{r:.1f}%<extra></extra>"))
    fig.update_layout(polar=dict(angularaxis=dict(direction="clockwise", rotation=90),
                                 radialaxis=dict(showticklabels=False, gridcolor="#EEE")))
    return _layout(fig, 360)


# Calendar heatmap: columns = years (long-term trend), rows = months (season). Darker = more attacks.
# Only records with an exact year and month can be placed; the rest is not guessed.
def calendar(d, selection):
    part = d[selected_mask(d, selection, ignore=["month_name", "year_exact"])]
    s = part[~part["year_is_range"] & part["month_num"].notna()]
    years = list(range(int(d["year_start"].min()), int(d["year_end"].max()) + 1))
    grid = s.groupby(["month_name", "year_start"]).size().unstack(fill_value=0).reindex(index=MONTHS, columns=years, fill_value=0)
    fig = go.Figure(go.Heatmap(z=grid.values, x=years, y=MONTHS, xgap=1, ygap=1,
                               colorscale=[[0, "#F4F6F8"], [0.001, "#C6DBEF"], [1, "#08306B"]],
                               colorbar=dict(title="attacks", thickness=10, len=0.8),
                               hovertemplate="%{y} %{x}: %{z} attacks<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, 320)


# Stacked area: attacks per year, split by animal family (exact years only). Shows the long-term trend
# and which family drives it; note that the trend mixes real change with more reporting in later years.
def year_area(d, selection):
    part = d[selected_mask(d, selection, ignore=["year_exact"])]
    part = part[~part["year_is_range"]]
    g = part.groupby(["year_start", "Family"]).size().unstack(fill_value=0)
    years = range(int(d["year_start"].min()), int(d["year_end"].max()) + 1)
    g = g.reindex(years, fill_value=0)
    fig = go.Figure()
    for family, colour in FAMILY_COLOURS.items():
        if family in g:
            fig.add_trace(go.Scatter(x=list(years), y=g[family], stackgroup="one", name=FAMILY_NAMES[family],
                                     line=dict(width=0.5, color=colour), fillcolor=_rgba(colour, 0.75),
                                     hovertemplate="%{x}: %{y} attacks<extra>" + FAMILY_NAMES[family] + "</extra>"))
    fig.update_yaxes(title="attacks per year", gridcolor="#EEE")
    fig.update_xaxes(gridcolor="#EEE")
    return _layout(fig, 320, legend=True)


# 100% stacked bars: time of day per species (where known, n >= 10). Day / twilight / night use
# light-to-dark colours, matching the order of the day.
def daytime_species(d, selection):
    part = d[selected_mask(d, selection, ignore=["species", "daytime_label"])]
    known = part[part["daytime_label"] != "Unknown"]
    share = pd.crosstab(known["species"], known["daytime_label"], normalize="index") * 100
    n = known["species"].value_counts()
    share = share[n.reindex(share.index) >= 10]
    if "night" in share:
        share = share.sort_values("night")
    fig = go.Figure()
    for time in ["day", "twilight", "night"]:
        if time in share:
            fig.add_trace(go.Bar(y=share.index, x=share[time], orientation="h", name=time, marker_color=DAYTIME_COLOURS[time],
                                 customdata=[[time]] * len(share),
                                 hovertemplate="%{y}: %{x:.0f}% at " + time + "<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(ticksuffix="%", range=[0, 100], gridcolor="#EEE")
    return _layout(fig, max(260, 70 + 28 * len(share)), legend=True)


# =====================================================================================================
# Page 7 - Rich and poor countries (socio-economic context)
# Income class = World Bank class of the COUNTRY in 2010 (by gross national income per person), not of the victim.
# =====================================================================================================
INCOME = "income_class_2010_label"
INCOMES = ORDER[INCOME]


def _legend_on_top(fig):
    fig.update_layout(legend=dict(y=1.02, yanchor="bottom"), margin=dict(t=40))
    return fig


def _income_opacity(selection):
    chosen = selection.get(INCOME)
    return [1 if not chosen or c == chosen else 0.3 for c in INCOMES]


# Stacked bars: number of DEATHS per income class, split by animal family. Shows both where people died
# (mostly lower-income countries) and which animals caused it (mostly cats = tigers and lions).
def deaths_income(d, selection):
    part = d[selected_mask(d, selection, ignore=[INCOME]) & (d["outcome_label"] == "fatal")]
    g = part.groupby([INCOME, "Family"]).size().unstack(fill_value=0).reindex(INCOMES, fill_value=0)
    total = g.sum(axis=1)
    fig = go.Figure()
    for family, colour in FAMILY_COLOURS.items():
        if family in g:
            fig.add_trace(go.Bar(y=INCOMES, x=g[family], orientation="h", name=FAMILY_NAMES[family],
                                 marker=dict(color=colour, opacity=_income_opacity(selection)),
                                 hovertemplate="%{y}: %{x} deaths by " + FAMILY_NAMES[family] + "<extra></extra>"))
    fig.add_trace(go.Scatter(y=INCOMES, x=total, mode="text", showlegend=False, hoverinfo="skip",
                             text=[f"  {p:.0%} of deaths" if total.sum() else "" for p in total / max(total.sum(), 1)],
                             textposition="middle right", textfont=dict(size=11)))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(categoryorder="array", categoryarray=INCOMES[::-1])
    fig.update_xaxes(title="people killed", gridcolor="#EEE", range=[0, max(total.max(), 1) * 1.5])
    return _legend_on_top(_layout(fig, 320, legend=True))


def fatal_income(d, selection):
    fig = fatal_dots(d, selection, INCOME)
    fig.update_yaxes(categoryorder="array", categoryarray=INCOMES[::-1])
    return fig


# Dumbbell: per income class, % of victims who were working (brown) and % who were on a recreational trip (blue),
# joined by a line. The two dots swap sides between poorer and richer countries.
def work_vs_leisure(d, selection):
    part = d[selected_mask(d, selection, ignore=[INCOME])]
    known = part[part["activity_macro"] != "Unknown"]
    share = pd.crosstab(known[INCOME], known["activity_macro"], normalize="index").reindex(INCOMES) * 100
    n = known[INCOME].value_counts().reindex(INCOMES, fill_value=0)
    work = share.get("work/subsistence", pd.Series(0, index=INCOMES)).fillna(0)
    fun = share.get("recreational activities", pd.Series(0, index=INCOMES)).fillna(0)
    fig = go.Figure()
    for inc in INCOMES:
        fig.add_trace(go.Scatter(x=[work[inc], fun[inc]], y=[inc, inc], mode="lines", line=dict(color="#DDD", width=6),
                                 hoverinfo="skip", showlegend=False))
    for values, name, colour in ((work, "working (farming, herding, fishing, collecting)", ACTIVITY_COLOURS["work/subsistence"]),
                                 (fun, "recreation (hiking, sport, camping)", ACTIVITY_COLOURS["recreational activities"])):
        fig.add_trace(go.Scatter(x=values, y=INCOMES, mode="markers+text", name=name, customdata=n,
                                 marker=dict(size=14, color=colour, opacity=_income_opacity(selection)),
                                 text=[f"{v:.0f}%" for v in values], textposition="top center", textfont=dict(size=10),
                                 hovertemplate="%{y}: %{x:.0f}% (of %{customdata} with known activity)<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=INCOMES[::-1])
    fig.update_xaxes(range=[-5, 105], ticksuffix="%", gridcolor="#EEE", title="% of victims (where activity is known)")
    return _legend_on_top(_layout(fig, 340, legend=True))


# Lines: reported attacks per decade, one line per income class (exact years only).
# The increase is partly more reporting (internet, news) in later decades, not only more attacks.
def income_trend(d, selection):
    part = d[selected_mask(d, selection, ignore=[INCOME]) & ~d["year_is_range"]]
    g = part.groupby([(part["year_start"] // 10 * 10), INCOME]).size().unstack(fill_value=0)
    fig = go.Figure()
    for inc in INCOMES:
        if inc in g:
            chosen = selection.get(INCOME)
            fig.add_trace(go.Scatter(x=[f"{x}s" for x in g.index], y=g[inc], mode="lines+markers", name=inc,
                                     line=dict(color=INCOME_COLOURS[inc], width=4 if inc == chosen else 2.5),
                                     opacity=1 if not chosen or inc == chosen else 0.3, customdata=[inc] * len(g),
                                     hovertemplate=inc + ", %{x}: %{y} attacks<extra></extra>"))
    fig.update_yaxes(title="reported attacks", gridcolor="#EEE")
    return _layout(fig, 320, legend=True)


# Categorical choropleth: the World Bank income class of each country with attacks (same colours as the
# other charts on this page). Click a country to select it.
def income_map(d, selection):
    part = d[selected_mask(d, selection, ignore=["country_iso3", INCOME])]
    g = part.groupby("country_iso3").agg(income=(INCOME, "first"), n=("row_id", "size")).reset_index()
    g["country"] = g["country_iso3"].map(_country_names(d))
    fig = px.choropleth(g, locations="country_iso3", color="income", color_discrete_map=INCOME_COLOURS,
                        category_orders={"income": INCOMES}, hover_name="country", custom_data=["n"])
    fig.update_traces(hovertemplate="%{hovertext}: %{customdata[0]} attacks<extra></extra>", marker_line_color="white")
    fig = _geo(fig)
    fig.update_layout(legend_title_text="")
    return fig


# Bars: share of victims who were children, per income class (where age is known), with the 95% interval.
# The paper expected more children in poorer countries; low- and high-income countries are about equal.
def child_income(d, selection):
    part = d[selected_mask(d, selection, ignore=[INCOME])]
    known = part[part["age_label"] != "Unknown"]
    if known.empty:
        return empty_figure()
    g = known.groupby(INCOME)["age_label"].agg(k=lambda s: (s == "child").sum(), n="size").reindex(INCOMES, fill_value=0)
    p = g["k"] / g["n"].where(g["n"] > 0)
    ci = [wilson(k, n) for k, n in zip(g["k"], g["n"])]
    fig = go.Figure(go.Bar(y=INCOMES, x=p, orientation="h", marker=dict(color=[INCOME_COLOURS[i] for i in INCOMES],
                                                                        opacity=_income_opacity(selection)),
                           error_x=dict(type="data", symmetric=False, array=[h - v for (_, h), v in zip(ci, p.fillna(0))],
                                        arrayminus=[v - l for (l, _), v in zip(ci, p.fillna(0))], color="#777", thickness=1.5),
                           customdata=g["n"], hovertemplate="%{y}: %{x:.0%} children (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=INCOMES[::-1])
    fig.update_xaxes(tickformat=".0%", range=[0, 0.5], gridcolor="#EEE", title="share of victims who were children")
    return _layout(fig, 260)


# ---------- What a click on each chart selects ----------
def click_to_selection(key, point, rows, cols):
    x, y = point.get("x"), point.get("y")
    country = point.get("location") or point.get("customdata")
    rules = {
        "species_bars": lambda: {"species": y},
        "matrix": lambda: {rows: y, cols: x},
        "region_species_matrix": lambda: {"macro-area": y, "species": x},
        "activity_species_matrix": lambda: {"activity_macro": y, "species": x},
        "fatal_scenario": lambda: {"scenario_label": y},
        "fatal_species": lambda: {"species": y},
        "fatal_daytime": lambda: {"daytime_label": y},
        "fatal_map": lambda: {"country_iso3": country},
        "count_map": lambda: {"country_iso3": country},
        "point_map": lambda: {"country_iso3": country},
        "top_scenario_map": lambda: {"country_iso3": country},
        "top_activity_map": lambda: {"country_iso3": country},
        "child_map": lambda: {"country_iso3": country},
        "marimekko": lambda: {"income_class_2010_label": point["customdata"][0], "activity_macro": point["customdata"][1]},
        "activity_bars": lambda: {"activity": y},
        "party_bars": lambda: {"party_label": y},
        "child_share": lambda: {"species": y},
        "month_rose": lambda: {"month_name": point.get("theta")},
        "calendar": lambda: {"year_exact": str(x), "month_name": y},
        "year_area": lambda: {"year_exact": str(int(x))},
        "daytime_species": lambda: {"species": y, "daytime_label": point["customdata"][0]},
        "deaths_income": lambda: {INCOME: y},
        "fatal_income": lambda: {INCOME: y},
        "work_vs_leisure": lambda: {INCOME: y},
        "child_income": lambda: {INCOME: y},
        "income_trend": lambda: {INCOME: point["customdata"]},
        "income_map": lambda: {"country_iso3": country},
    }
    return rules[key]() if key in rules else None
