# Step 1: load the raw Excel file, clean it and add readable labels.
# Own code. Libraries used: pandas (tables), pyproj (UTM -> lat/lon).
# Input:  data/raw/carnivore_attacks_enriched.xlsx
# Output: data/processed/incidents_clean.parquet

import re
import pandas as pd
from pyproj import Transformer

df = pd.read_excel("data/raw/carnivore_attacks_enriched.xlsx", sheet_name="Enriched incidents")

# case_id is not unique (5477 appears 3 times), so we add our own unique row id.
df.insert(0, "row_id", range(len(df)))
df["case_id_duplicate"] = df["case_id"].duplicated(keep=False)
# One row is an exact copy of another row. We flag it instead of dropping it
# (the paper's S1 Table also counts it: wolf N = 414).
df["is_exact_duplicate"] = df.drop(columns="row_id").duplicated()

# Text columns: strip whitespace, turn blanks into missing values.
text_cols = df.select_dtypes("object").columns
df[text_cols] = df[text_cols].astype(str).apply(lambda s: s.str.strip())
df[text_cols] = df[text_cols].replace({"nan": None, "": None, "NaT": None})


# ---------- Labels for coded columns (see README for which are verified / inferred) ----------
outcome = {1: "injury", 2: "fatal"}
age = {1: "child", 2: "adult"}
sex = {1: "male", 2: "female"}  # inferred
# daytime and party: verified against S2 File (Fig B, Fig D and the predatory-attack percentages)
daytime = {"1": "twilight", "2": "day", "3": "night"}
party = {1: "child alone", 2: "adult alone", 3: "child in group", 4: "adult in group", 5: "other"}
scenario = {"1": "defensive female with offspring", "2": "sudden encounter",
            "3_4": "food-related", "5": "predatory / unprovoked", "6": "animal wounded / trapped",
            "8": "dog-related", "10_12": "animal approached / provoked"}

df["outcome_label"] = df["conflict_end"].map(outcome).fillna("Unknown")
df["age_label"] = df["age_class"].map(age).fillna("Unknown")
df["sex_label"] = df["sex_human"].map(sex).fillna("Unknown")
df["daytime_label"] = df["daytime"].map(daytime).fillna("Unknown")
df["party_label"] = df["hum_party_composition"].map(party).fillna("Unknown")
df["scenario_label"] = df["scenario"].map(scenario).fillna("Unknown")
df["location_label"] = df["location"].replace("agricoltural field", "agricultural field").fillna("Unknown")

# Activity: lower case; the numeric codes (1-16) are not documented, so we keep them as "code N".
df["activity"] = df["hum_activity"].str.lower()
df.loc[df["activity"].str.isdigit() == True, "activity"] = "code " + df["activity"]


# ---------- Year ----------
# "2000-2015" -> start 2000, end 2015. A single year -> start = end.
years = df["year"].str.split("-", expand=True)
df["year_start"] = years[0].astype(int)
df["year_end"] = years[1].fillna(years[0]).astype(int)
df["year_is_range"] = df["year_start"] != df["year_end"]
df["year_mid"] = (df["year_start"] + df["year_end"]) / 2

# Decade only if the whole year range falls inside one decade.
same_decade = df["year_start"] // 10 == df["year_end"] // 10
df["decade"] = (df["year_start"] // 10 * 10).where(same_decade).astype("Int64")


# ---------- Month ----------
df["month_is_range"] = df["month"].str.contains("-") == True
df["month_num"] = pd.to_numeric(df["month"], errors="coerce").astype("Int64")


# ---------- Time precision (nothing finer than month is shown in the app) ----------
df["time_precision"] = "year_range"
df.loc[~df["year_is_range"], "time_precision"] = "year"
df.loc[~df["year_is_range"] & df["month_num"].notna(), "time_precision"] = "month"
df.loc[df["date"].notna(), "time_precision"] = "day"


# ---------- Coordinates ----------
def to_number(text):
    """Decimal degrees, or 'DD.MM.mmm' (degrees.minutes.decimal-minutes)."""
    if text is None:
        return None
    text = re.sub(r"[^0-9.\-]", "", text)  # removes stray symbols such as a broken degree sign
    if text.count(".") == 2:
        d, m, mm = text.split(".")
        return int(d) + float(m + "." + mm) / 60
    return float(text)

df["lat"] = df["approx_latitude"].map(to_number)
df["lon"] = df["approx_longitude"].map(to_number)

df["coord_precision"] = "exact"
df.loc[df["approx_latitude"].str.count(r"\.") == 2, "coord_precision"] = "dms_converted"

# Tanzania: values are UTM metres (lat column = easting, lon column = northing).
# ASSUMPTION: zone 37S (EPSG:32737).
tz = df["country"] == "Tanzania"
utm_to_wgs = Transformer.from_crs("EPSG:32737", "EPSG:4326", always_xy=True)
lon_tz, lat_tz = utm_to_wgs.transform(df.loc[tz, "lat"].values, df.loc[tz, "lon"].values)
df.loc[tz, "lat"] = lat_tz
df.loc[tz, "lon"] = lon_tz
df.loc[tz, "coord_precision"] = "utm_converted"

# A point needs both lat and lon.
no_point = df["lat"].isna() | df["lon"].isna()
df.loc[no_point, ["lat", "lon"]] = None
df.loc[no_point, "coord_precision"] = "none"

# Points shared by many records are area centres (e.g. 587 rows at one "Kashmir valley" point),
# not attack sites. A point used by 10 or more records is marked "area_centroid".
df["point_n_records"] = df.groupby(["lat", "lon"])["row_id"].transform("size")
df.loc[df["point_n_records"] >= 10, "coord_precision"] = "area_centroid"


# ---------- Country and admin-1 (US states / Canadian provinces) ----------
df["country"] = df["country"].str.title().replace({"Massachussets": "Massachusetts", "Nw Territories": "Northwest Territories"})

us_states = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
             "Florida", "Georgia", "Idaho", "Kansas", "Kentucky", "Maine", "Massachusetts", "Michigan",
             "Minnesota", "Montana", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
             "North Carolina", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "Tennessee",
             "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"]
ca_provinces = ["Alberta", "British Columbia", "Manitoba", "New Brunswick", "Newfoundland And Labrador",
                "Northwest Territories", "Nova Scotia", "Nunavik", "Nunavut", "Ontario", "Quebec",
                "Saskatchewan", "Yukon"]  # Nunavik is a region of northern Quebec
iso3 = {"Bhutan": "BTN", "Botswana": "BWA", "Brazil": "BRA", "Bulgaria": "BGR", "Chile": "CHL",
        "Croatia": "HRV", "Estonia": "EST", "Finland": "FIN", "Greece": "GRC", "Guyana": "GUY",
        "India": "IND", "Iran": "IRN", "Israel": "ISR", "Italy": "ITA", "Japan": "JPN", "Kenya": "KEN",
        "Latvia": "LVA", "Mexico": "MEX", "Nepal": "NPL", "North Macedonia": "MKD", "Norway": "NOR",
        "Pakistan": "PAK", "Poland": "POL", "Romania": "ROU", "Russia": "RUS", "Slovakia": "SVK",
        "Slovenia": "SVN", "Spain": "ESP", "Sri Lanka": "LKA", "Sweden": "SWE", "Tanzania": "TZA",
        "Turkey": "TUR", "Ukraine": "UKR", "Venezuela": "VEN", "Zimbabwe": "ZWE"}

df["admin1"] = df["country"].where(df["country"].isin(us_states + ca_provinces))
df["country_iso3"] = df["country"].map(iso3)
df.loc[df["country"].isin(us_states), "country_iso3"] = "USA"
df.loc[df["country"].isin(ca_provinces), "country_iso3"] = "CAN"


# ---------- Season (simple month groups, same for every country) ----------
season = {11: "winter (Nov-Feb)", 12: "winter (Nov-Feb)", 1: "winter (Nov-Feb)", 2: "winter (Nov-Feb)",
          3: "summer (Mar-Jun)", 4: "summer (Mar-Jun)", 5: "summer (Mar-Jun)", 6: "summer (Mar-Jun)",
          7: "rainy (Jul-Oct)", 8: "rainy (Jul-Oct)", 9: "rainy (Jul-Oct)", 10: "rainy (Jul-Oct)"}
df["season"] = df["month_num"].map(season).fillna("Unknown")


# ---------- Source type (from the free-text reference) ----------
ref = df["References/information sources"].str.lower()
df["source_type"] = "other"
df.loc[ref.str.contains(r"et al|\d{4}|trust of india"), "source_type"] = "literature"
df.loc[ref.str.contains("media|http"), "source_type"] = "media"
df.loc[ref.str.contains("interview"), "source_type"] = "interview"
df.loc[ref.str.contains("official|department|records"), "source_type"] = "official"


df.to_parquet("data/processed/incidents_clean.parquet", index=False)
print("Step 1 done:", df.shape)
