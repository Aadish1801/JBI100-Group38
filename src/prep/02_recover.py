# Step 2: deterministic recoveries of missing values. Every recovered value is flagged.
# Own code. Library used: pandas.
# Input:  data/processed/incidents_clean.parquet
# Output: data/processed/incidents.parquet

import pandas as pd

df = pd.read_parquet("data/processed/incidents_clean.parquet")

# 1) Age from party composition: codes 1/3 always mean a child, codes 2/4 an adult.
party_to_age = {1: "child", 3: "child", 2: "adult", 4: "adult"}
from_party = df["hum_party_composition"].map(party_to_age)
df["age_recovered"] = (df["age_label"] == "Unknown") & from_party.notna()
df.loc[df["age_recovered"], "age_label"] = from_party

# 2) Activity macro-category from the detailed activity.
# Only use activities that map to exactly ONE macro-category in the rows we already have.
# Ambiguous ones (e.g. "walking" -> work or other) are left as Unknown: picking one would be guessing.
pairs = df.dropna(subset=["activity", "hum_activity_macro_categories"])
n_macros = pairs.groupby("activity")["hum_activity_macro_categories"].nunique()
unique_map = pairs.groupby("activity")["hum_activity_macro_categories"].first()[n_macros == 1]

df["activity_macro"] = df["hum_activity_macro_categories"]
df["activity_macro_recovered"] = df["activity_macro"].isna() & df["activity"].isin(unique_map.index)
df.loc[df["activity_macro_recovered"], "activity_macro"] = df["activity"].map(unique_map)

df["activity_macro"] = df["activity_macro"].fillna("Unknown")
df["activity"] = df["activity"].fillna("Unknown")

df.to_parquet("data/processed/incidents.parquet", index=False)
print("Step 2 done:", df.shape)
print("age recovered:", df["age_recovered"].sum(), "| activity_macro recovered:", df["activity_macro_recovered"].sum())
