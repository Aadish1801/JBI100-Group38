# Loads the prepared data and holds small helpers shared by all views.
# Own code. Library used: pandas.

import math
import pandas as pd

df = pd.read_parquet("data/processed/incidents.parquet")
country_year = pd.read_parquet("data/processed/country_year.parquet")

# Readable country names (US states / Canadian provinces -> their country).
df["country_name"] = df["country"].where(df["admin1"].isna(),
                                         df["country_iso3"].map({"USA": "United States", "CAN": "Canada"}))
df["decade_label"] = (df["decade"].astype(str) + "s").replace("<NA>s", "Unknown (range)")
df["year_exact"] = df["year_start"].where(~df["year_is_range"]).astype("Int64").astype(str)
df["month_name"] = df["month_num"].map({1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun", 7: "Jul",
                                        8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}).fillna("Unknown")
# Undocumented activity codes (all brown bear records from Bombieri et al. 2019): say so in the label.
activity = df["activity"].astype(str)
df["activity"] = activity.where(~activity.str.startswith("code "), "brown bear record (" + activity + ")")

# Attributes the user can pick, with readable names.
NAMES = {
    "species": "Species", "Family": "Animal family", "activity_macro": "Human activity (group)",
    "activity": "Human activity (detailed)", "scenario_label": "Attack scenario",
    "location_label": "Setting", "daytime_label": "Time of day", "season": "Season",
    "age_label": "Victim age", "sex_label": "Victim sex (inferred)", "party_label": "Victim party",
    "outcome_label": "Outcome", "income_class_2010_label": "Country income class (2010)",
    "macro-area": "Region", "country_name": "Country", "decade_label": "Decade",
    "source_type": "Source type", "coord_precision": "Location precision",
    "time_precision": "Date precision", "year_exact": "Year", "month_name": "Month",
}
CATEGORY_ATTRS = [a for a in NAMES if a not in ("year_exact", "month_name")]

# Fixed order for ordinal attributes; everything else is sorted by count. "Unknown" always last.
ORDER = {
    "daytime_label": ["day", "twilight", "night"],
    "season": ["winter (Nov-Feb)", "summer (Mar-Jun)", "rainy (Jul-Oct)"],
    "age_label": ["child", "adult"],
    "outcome_label": ["injury", "fatal"],
    "income_class_2010_label": ["low income", "lower-middle income", "upper-middle income", "high income"],
    "party_label": ["child alone", "child in group", "adult alone", "adult in group", "other"],
    "decade_label": ["1950s", "1960s", "1970s", "1980s", "1990s", "2000s", "2010s"],
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Colours. Okabe-Ito blue for the selection, grey for baseline / Unknown,
# a sequential orange-red scale only for the fatal share.
SELECT = "#0072B2"
BASE = "#BDBDBD"
UNKNOWN = "#E0E0E0"
FATAL = "#B2182B"
FATAL_SCALE = [[0, "#FEE8C8"], [0.5, "#EF6548"], [1, "#7F0000"]]

# Fixed colours per category, reused on every page so a colour always means the same thing.
FAMILY_COLOURS = {"Felidae": "#E69F00", "Canidae": "#7A7A7A", "Ursidae": "#8C5A3C"}
FAMILY_NAMES = {"Felidae": "cats", "Canidae": "dogs & wolves", "Ursidae": "bears"}
SPECIES_FAMILY = df.groupby("species")["Family"].first().to_dict()
SCENARIO_COLOURS = {
    "predatory / unprovoked": "#D55E00", "sudden encounter": "#0072B2",
    "defensive female with offspring": "#009E73", "food-related": "#E69F00",
    "animal wounded / trapped": "#CC79A7", "dog-related": "#56B4E9",
    "animal approached / provoked": "#8C7B3F", "Unknown": "#D0D0D0",
}
ACTIVITY_COLOURS = {"work/subsistence": "#8C5A3C", "recreational activities": "#0072B2",
                    "hunting/poaching": "#009E73", "children playing": "#E69F00", "other": "#B9B9B9",
                    "Unknown": "#D0D0D0"}
INCOME_COLOURS = {"low income": "#B35806", "lower-middle income": "#F1A340",  # ordinal: orange = poorer,
                  "upper-middle income": "#998EC3", "high income": "#542788"}  # purple = richer
DAYTIME_COLOURS = {"day": "#F2C14E", "twilight": "#C57B57", "night": "#2E3A59", "Unknown": "#D0D0D0"}


def categories(series, attr):
    """Categories of an attribute in display order, 'Unknown'-like values last."""
    present = list(series.value_counts().index)
    if attr in ORDER:
        cats = [c for c in ORDER[attr] if c in present] + [c for c in present if c not in ORDER[attr]]
    else:
        cats = present
    unknown = [c for c in cats if str(c).startswith("Unknown") or c == "none"]
    return [c for c in cats if c not in unknown] + unknown


def filter_data(species, regions, years):
    """Filters from the control panel. Year ranges are kept only if they lie fully inside the slider."""
    d = df
    if species:
        d = d[d["species"].isin(species)]
    if regions:
        d = d[d["macro-area"].isin(regions)]
    return d[(d["year_start"] >= years[0]) & (d["year_end"] <= years[1])]


def selected_mask(d, selection, ignore=()):
    """True for rows that match every attribute = value pair of the selection.
    `ignore` skips attributes: a chart that shows attribute X ignores a selection on X itself,
    so it keeps showing all its categories (with the selected one highlighted)."""
    mask = pd.Series(True, index=d.index)
    for attr, value in (selection or {}).items():
        if attr not in ignore and attr in d.columns:
            mask &= d[attr].astype(str) == str(value)
    return mask


def wilson(k, n, z=1.96):
    """95% Wilson confidence interval for a proportion k/n (returns low, high)."""
    if n == 0:
        return (0, 0)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)
