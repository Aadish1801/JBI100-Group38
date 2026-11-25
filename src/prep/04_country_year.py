# Step 4: build the country-year table (one row per country x year) and add context to it.
# Own code. Library used: pandas.
# Input:  data/processed/incidents.parquet, data/external/wdi.parquet
# Output: data/processed/country_year.parquet, and ctx_source added to incidents.parquet
#
# Context indicators are country-level values for one year. Rows with a year RANGE are not
# matched (we do not know which year to use), so they are left out of this table.

import pandas as pd

df = pd.read_parquet("data/processed/incidents.parquet")
wdi = pd.read_parquet("data/external/wdi.parquet")

exact = df[~df["year_is_range"]].copy()
exact["year"] = exact["year_start"]  # single year (raw "year" column is text)

# ---------- Attack counts per country-year ----------
cy = exact.groupby(["country_iso3", "year"]).agg(
    n_attacks=("row_id", "size"),
    n_fatal=("outcome_label", lambda s: (s == "fatal").sum()),
    n_known_outcome=("outcome_label", lambda s: (s != "Unknown").sum()),
    species_mix=("species", lambda s: ", ".join(f"{k} ({v})" for k, v in s.value_counts().items())),
).reset_index()
cy["fatality_share"] = cy["n_fatal"] / cy["n_known_outcome"]  # NaN when no outcome is known
cy["decade"] = cy["year"] // 10 * 10

# Income class is fixed per country (2010 classification).
income = df.groupby("country_iso3")["income_class_2010_label"].first()
cy["income_class"] = cy["country_iso3"].map(income)

# ---------- Context values provided in the enriched file ----------
# Nunavik (Canada) was given USA values in the source, so we skip it when reading provided values.
provided_cols = ["agricultural_land_pct", "forest_area_pct", "internet_users_pct", "co2_emissions_tonnes_per_capita"]
provided = exact[exact["country"] != "Nunavik"].groupby(["country_iso3", "year"])[provided_cols].first().reset_index()
cy = cy.merge(provided, on=["country_iso3", "year"], how="left")

# ---------- Fill from World Bank, exact country + year only ----------
cy = cy.merge(wdi.add_suffix("_wdi").rename(columns={"country_iso3_wdi": "country_iso3", "year_wdi": "year"}),
              on=["country_iso3", "year"], how="left")

has_provided = cy["forest_area_pct"].notna()
for col in ["agricultural_land_pct", "forest_area_pct", "internet_users_pct"]:
    cy[col] = cy[col].fillna(cy[col + "_wdi"])

cy["ctx_source"] = "none"
cy.loc[cy["forest_area_pct"].notna() | cy["internet_users_pct"].notna(), "ctx_source"] = "wdi"
cy.loc[has_provided, "ctx_source"] = "provided"

# New indicators come only from the World Bank.
cy["population_density"] = cy["population_density_wdi"]
cy["rural_population_pct"] = cy["rural_population_pct_wdi"]
cy["co2_per_capita_wdi"] = cy["co2_per_capita_wdi_wdi"]

cy = cy.drop(columns=[c for c in cy.columns if c.endswith("_wdi") and c != "co2_per_capita_wdi"])
cy.to_parquet("data/processed/country_year.parquet", index=False)

# ---------- Add ctx_source to the incidents ----------
source = cy.set_index(["country_iso3", "year"])["ctx_source"]
key = list(zip(df["country_iso3"], df["year_start"]))
df["ctx_source"] = [source.get(k, "none") for k in key]
df.loc[df["year_is_range"], "ctx_source"] = "none (year range)"
df.to_parquet("data/processed/incidents.parquet", index=False)

print("Step 4 done: country_year", cy.shape)
print(cy["ctx_source"].value_counts().to_dict())
